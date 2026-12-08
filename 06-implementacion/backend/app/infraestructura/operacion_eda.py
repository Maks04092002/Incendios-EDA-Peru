"""Health probes and diagnostics with fixed response fields."""
import json
import logging
from datetime import datetime, timezone

from .broker import BrokerLocal


class EventoJSON(logging.Formatter):
    def format(self, record):
        campos = {
            'instante': datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            'nivel': record.levelname,
            'componente': record.name,
            'accion': record.getMessage(),
        }
        for nombre in ('evento_id', 'correlacion_id', 'intento', 'consumidor', 'error_tipo'):
            if hasattr(record, nombre):
                campos[nombre] = getattr(record, nombre)
        return json.dumps(campos, ensure_ascii=False)


def configurar_logs():
    logger = logging.getLogger('app')
    if not any(isinstance(h.formatter, EventoJSON) for h in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(EventoJSON())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False


class OperacionEDA:
    def __init__(self, repo, broker, cache):
        self.repo = repo
        self.broker = broker
        self.cache = cache

    def estado(self, worker_en_marcha=True, relay_en_marcha=True):
        postgres = self.repo.salud()
        broker_ok = postgres
        consumidores = worker_en_marcha
        if isinstance(self.broker, BrokerLocal):
            # Sin PostgreSQL no se puede entregar ni consultar la cola local.
            if postgres:
                try:
                    with self.repo.conexion() as db:
                        db.execute('SELECT 1 FROM entregas LIMIT 1')
                except Exception:
                    broker_ok = False
        else:
            try:
                colas = self.broker.diagnostico()
                consumidores = all(c['consumidores'] > 0 for n, c in colas.items() if n != 'fallidos')
                broker_ok = True
            except Exception:
                broker_ok = consumidores = False
        if relay_en_marcha is None:
            relay_en_marcha = False
            if postgres:
                try:
                    with self.repo.conexion() as db:
                        fila = db.execute(
                            "SELECT vista_en > clock_timestamp()-interval '15 seconds' AS vigente "
                            "FROM eda_relay_heartbeat WHERE id=1"
                        ).fetchone()
                    relay_en_marcha = bool(fila and fila['vigente'])
                except Exception:
                    pass
        cache = 'sin_configurar'
        if self.cache is not None:
            try:
                cache = 'disponible' if self.cache.ping() else 'degradado'
            except Exception:
                cache = 'degradado'
        listo = bool(postgres and broker_ok and consumidores and relay_en_marcha)
        return {
            'listo': listo,
            'estado': ('degradado' if cache == 'degradado' else 'disponible') if listo else 'no_disponible',
            'dependencias': {'postgres': postgres, 'broker': broker_ok, 'consumidores': consumidores,
                             'relay': relay_en_marcha, 'redis': cache},
        }

    def metricas(self):
        with self.repo.conexion() as db:
            outbox = db.execute("""
                SELECT count(*) FILTER (WHERE publicado_en IS NULL) AS pendientes,
                       count(*) FILTER (WHERE publicado_en IS NOT NULL) AS confirmados,
                       COALESCE(sum(GREATEST(intentos-1,0)),0) AS reintentos,
                       count(*) FILTER (WHERE ultimo_error IS NOT NULL) AS errores_pendientes,
                       COALESCE(EXTRACT(epoch FROM clock_timestamp()-min(creada_en)
                           FILTER (WHERE publicado_en IS NULL)),0) AS mayor_espera_s
                FROM outbox_eda
            """).fetchone()
            procesamiento = db.execute("""
                SELECT consumidor, resultado, count(*) AS eventos, sum(veces) AS intentos
                FROM eda_resultados_consumo GROUP BY consumidor, resultado
            """).fetchall()
            sql = db.execute("""
                SELECT count(*) FILTER (WHERE estado='PENDIENTE') AS pendientes,
                       count(*) FILTER (WHERE estado='FALLIDO') AS fallidos,
                       count(*) FILTER (WHERE estado='PROCESADO') AS procesados,
                       COALESCE(sum(GREATEST(intentos-1,0)),0) AS reintentos,
                       COALESCE(EXTRACT(epoch FROM clock_timestamp()-min(encolada_en)
                           FILTER (WHERE estado='PENDIENTE')),0) AS mayor_espera_s
                FROM entregas
            """).fetchone() if isinstance(self.broker, BrokerLocal) else None
        if sql is not None:
            colas = sql
        else:
            try:
                colas = self.broker.diagnostico()
            except Exception:
                colas = None
        return {'outbox': outbox, 'procesamiento': procesamiento, 'colas': colas}


def observar_consumo(repo, consumidor, handler):
    def observado(evento):
        resultado = 'procesado'
        try:
            return handler(evento)
        except Exception:
            resultado = 'error'
            raise
        finally:
            # La telemetría no debe cambiar el resultado de entrega.
            try:
                with repo.conexion() as db:
                    db.execute(
                        'INSERT INTO eda_resultados_consumo(consumidor,evento_id,correlacion_id,resultado) '
                        'VALUES (%s,%s,%s,%s) '
                        'ON CONFLICT (consumidor,evento_id,resultado) DO UPDATE '
                        'SET veces=eda_resultados_consumo.veces+1, ultima_vez=clock_timestamp()',
                        (consumidor, evento.id, evento.correlacion_id, resultado),
                    )
            except Exception:
                logging.getLogger(__name__).warning('telemetria_no_disponible', extra={'consumidor': consumidor})
    return observado
