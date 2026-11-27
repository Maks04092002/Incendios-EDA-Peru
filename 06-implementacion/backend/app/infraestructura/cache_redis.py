"""Cache-aside de consultas de puntos. PostgreSQL es la fuente de verdad."""
import hashlib
import json
import logging
from app.dominio.modelos import DETECTADO

log = logging.getLogger(__name__)


class ConsultaConCache:
    def __init__(self, lectura, cache, namespace, ttl=15):
        if not 1 <= ttl <= 60:
            raise ValueError('CACHE_TTL_SECONDS debe estar entre 1 y 60')
        self.lectura, self.cache, self.ttl = lectura, cache, ttl
        self.namespace = namespace

    def consultar(self, tipo, filtros, limite=100, offset=0):
        # No cachear exportaciones, evaluaciones, alertas ni datos administrativos.
        if tipo != DETECTADO or limite > 500:
            return self.lectura.consultar(tipo, filtros, limite, offset)
        normalizado = json.dumps([tipo, filtros, limite, offset], sort_keys=True, separators=(',', ':'), allow_nan=False)
        key = f'incendios:consulta:v1:{self.namespace}:' + hashlib.sha256(normalizado.encode()).hexdigest()
        try:
            raw = self.cache.get(key)
            if raw is not None:
                value = json.loads(raw)
                if isinstance(value, list) and all(isinstance(item, dict) for item in value):
                    return value
        except Exception as exc:
            log.debug('Lectura de cache no disponible: %s', type(exc).__name__)
        # Si Redis falla, se consulta PostgreSQL; no se ocultan fallos de PostgreSQL.
        value = self.lectura.consultar(tipo, filtros, limite, offset)
        try:
            payload = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
            if len(payload.encode()) <= 512_000:
                self.cache.set(key, payload, ex=self.ttl)
        except Exception as exc:
            log.debug('Escritura de cache no disponible: %s', type(exc).__name__)
        return value

    def obtener(self, tipo, id):
        return self.lectura.obtener(tipo, id)
