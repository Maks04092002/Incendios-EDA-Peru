"""Cache-aside de consultas de puntos. PostgreSQL es la fuente de verdad."""
import hashlib
import json
import logging
from threading import Lock
from time import monotonic
from app.dominio.modelos import DETECTADO

log = logging.getLogger(__name__)


class ConsultaConCache:
    def __init__(self, lectura, cache, namespace, ttl=15):
        if not 1 <= ttl <= 60:
            raise ValueError('CACHE_TTL_SECONDS debe estar entre 1 y 60')
        self.lectura, self.cache, self.ttl = lectura, cache, ttl
        self.namespace = namespace
        self._bandas = tuple(Lock() for _ in range(64))
        self._reintentar = 0.0

    def _leer(self, key):
        raw = self.cache.get(key)
        if raw is not None:
            value = json.loads(raw)
            if isinstance(value, list) and all(isinstance(item, dict) for item in value):
                return value

    def _degradada(self, exc):
        self._reintentar = monotonic() + 1
        log.debug('Cache no disponible: %s', type(exc).__name__)

    def consultar(self, tipo, filtros, limite=100, offset=0):
        # No cachear exportaciones, evaluaciones, alertas ni datos administrativos.
        if tipo != DETECTADO or limite > 500:
            return self.lectura.consultar(tipo, filtros, limite, offset)
        if monotonic() < self._reintentar:
            return self.lectura.consultar(tipo, filtros, limite, offset)
        normalizado = json.dumps([tipo, filtros, limite, offset], sort_keys=True, separators=(',', ':'), allow_nan=False)
        digest = hashlib.sha256(normalizado.encode()).hexdigest()
        key = f'incendios:consulta:v1:{self.namespace}:' + digest
        try:
            value = self._leer(key)
        except Exception as exc:
            self._degradada(exc)
            return self.lectura.consultar(tipo, filtros, limite, offset)
        if value is not None:
            return value
        lock = self._bandas[int(digest[:2], 16) % len(self._bandas)]
        if not lock.acquire(timeout=0.25):
            return self.lectura.consultar(tipo, filtros, limite, offset)
        try:
            if monotonic() >= self._reintentar:
                try:
                    value = self._leer(key)
                    if value is not None:
                        return value
                except Exception as exc:
                    self._degradada(exc)
            value = self.lectura.consultar(tipo, filtros, limite, offset)
            if monotonic() >= self._reintentar:
                try:
                    payload = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
                    if len(payload.encode()) <= 512_000:
                        self.cache.set(key, payload, ex=self.ttl)
                except Exception as exc:
                    self._degradada(exc)
            return value
        finally:
            lock.release()

    def obtener(self, tipo, id):
        return self.lectura.obtener(tipo, id)
