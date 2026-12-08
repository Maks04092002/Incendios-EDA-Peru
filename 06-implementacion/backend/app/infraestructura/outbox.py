"""Decisión durable y entrega al menos una vez de sus eventos derivados."""
from dataclasses import asdict
from contextlib import nullcontext
from threading import Event, Thread
from uuid import uuid4
import logging
import random
import re
import time

from psycopg.types.json import Jsonb

from app.dominio.modelos import ALERTA, DETECTADO, EVALUADO, Evento
from .broker import BrokerLocal
from .territorio import ContextoANPPostGIS

log = logging.getLogger(__name__)


class DecisionOutbox:
    def __init__(self, repo, evaluador, broker):
        self.repo = repo
        self.evaluador = evaluador
        self.broker = broker

    def aceptar(self, entrada, revision='automatica', actor=None, motivo=None):
        if entrada.tipo != DETECTADO:
            raise ValueError('Se requiere una observación')
        if revision != 'automatica' and (
            not actor or not motivo or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', revision)
        ):
            raise ValueError('La reevaluación requiere identificador, actor y motivo')
        with self.repo.conexion() as db:
            db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                       (f'{self.repo.schema}:decidir:{entrada.id}:{revision}',))
            previo = db.execute(
                'SELECT evaluacion_id, referencias_historicas FROM decisiones_eda WHERE evento_entrada=%s AND revision=%s',
                (entrada.id, revision),
            ).fetchone()
            if previo is not None:
                return previo['evaluacion_id']

            config = db.execute('SELECT alertas_demo, revision FROM configuracion WHERE id=1').fetchone()
            historicas = []
            if revision == 'automatica':
                historicas = [r['id'] for r in db.execute(
                    'SELECT r.id FROM registros r WHERE r.tipo=%s AND r.punto_id=%s AND NOT EXISTS (SELECT 1 FROM decisiones_eda d WHERE d.evaluacion_id=r.id) ORDER BY r.id',
                    (EVALUADO, entrada.correlacion_id),
                )]
            eventos = [] if historicas else self.evaluador.eventos(
                entrada, config['alertas_demo'], revision, territorio=ContextoANPPostGIS(db))
            resultado = eventos[0].datos if eventos else None
            evaluacion_id = resultado['id'] if resultado else None
            db.execute(
                """INSERT INTO decisiones_eda(evento_entrada, revision, punto_id, regla, configuracion,
                   evaluacion_id, resultado, referencias_historicas, actor, motivo)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (entrada.id, revision, entrada.correlacion_id, resultado['version_regla'] if resultado else None,
                 Jsonb(config if resultado else {}), evaluacion_id,
                 Jsonb(resultado) if resultado else None, Jsonb(historicas), actor, motivo),
            )
            for evento in eventos:
                db.execute(
                    'INSERT INTO outbox_eda(evento_id, evento_entrada, revision, payload) VALUES (%s,%s,%s,%s)',
                    (evento.id, entrada.id, revision, Jsonb(asdict(evento))),
                )
                if isinstance(self.broker, BrokerLocal):
                    self.broker.publicar_en(db, evento)
                    db.execute('UPDATE outbox_eda SET publicado_en=clock_timestamp(), intentos=1 WHERE evento_id=%s',
                               (evento.id,))
        log.info('decision_consolidada', extra={'evento_id': entrada.id, 'correlacion_id': entrada.correlacion_id})
        return evaluacion_id

    def reevaluar(self, punto_id, revision, actor, motivo):
        punto = self.repo.obtener(DETECTADO, punto_id)
        if punto is None:
            raise ValueError('Punto inexistente')
        if revision == 'automatica':
            raise ValueError('Identificador de reevaluación reservado')
        return self.aceptar(Evento.crear(DETECTADO, punto_id, punto), revision, actor, motivo)

    def publicar_uno(self, enviar=None):
        token = uuid4()
        with self.repo.conexion() as db:
            row = db.execute(
                """WITH candidata AS (
                       SELECT o.secuencia FROM outbox_eda o
                       WHERE o.publicado_en IS NULL AND o.disponible_en <= statement_timestamp()
                         AND (o.lease_hasta IS NULL OR o.lease_hasta <= statement_timestamp())
                         AND NOT EXISTS (
                              SELECT 1 FROM outbox_eda anterior
                              WHERE anterior.evento_entrada=o.evento_entrada AND anterior.revision=o.revision
                                AND anterior.secuencia<o.secuencia AND anterior.publicado_en IS NULL)
                       ORDER BY o.secuencia LIMIT 1 FOR UPDATE OF o SKIP LOCKED
                   )
                   UPDATE outbox_eda o SET lease=%s, lease_hasta=clock_timestamp()+interval '60 seconds',
                       intentos=o.intentos+1
                   FROM candidata WHERE o.secuencia=candidata.secuencia
                   RETURNING o.evento_id, o.payload, o.intentos""",
                (token,),
            ).fetchone()
        if row is None:
            return False

        evento = Evento.desde_dict(row['payload'])
        contexto = {'evento_id': evento.id, 'correlacion_id': evento.correlacion_id, 'intento': row['intentos']}
        try:
            (enviar if enviar is not None else self.broker.publicar)(evento)
        except Exception as exc:
            demora = min(60, 2**min(row['intentos'] - 1, 6)) + random.random()
            with self.repo.conexion() as db:
                db.execute(
                    """UPDATE outbox_eda SET ultimo_error=%s, lease=NULL, lease_hasta=NULL,
                       disponible_en=clock_timestamp()+%s*interval '1 second'
                       WHERE evento_id=%s AND lease=%s""",
                    (type(exc).__name__, demora, evento.id, token),
                )
            log.warning('outbox_reintento', extra={**contexto, 'error_tipo': type(exc).__name__})
        else:
            with self.repo.conexion() as db:
                db.execute(
                    """UPDATE outbox_eda SET publicado_en=clock_timestamp(), ultimo_error=NULL,
                       lease=NULL, lease_hasta=NULL WHERE evento_id=%s AND lease=%s""",
                    (evento.id, token),
                )
            log.info('outbox_confirmado', extra=contexto)
        return True

    def reconciliar(self, republish=False, evento_id=None):
        with self.repo.conexion() as db:
            pendientes = db.execute(
                """SELECT o.evento_id, o.payload->>'tipo' AS tipo, o.creada_en
                   FROM outbox_eda o WHERE o.publicado_en IS NOT NULL
                   AND o.publicado_en < clock_timestamp()-interval '30 seconds'
                   AND (%s::text IS NULL OR o.evento_id=%s)
                   AND (NOT EXISTS (
                       SELECT 1 FROM registros r
                       WHERE r.tipo=o.payload->>'tipo' AND r.id=o.payload->'datos'->>'id')
                       OR (o.payload->>'tipo'=%s AND o.payload->'datos'->>'canal'='SIMULADO'
                           AND NOT EXISTS (SELECT 1 FROM notificaciones n WHERE n.alerta_id=o.payload->'datos'->>'id')))
                   ORDER BY o.secuencia LIMIT 100""",
                (evento_id, evento_id, ALERTA),
            ).fetchall()
            if republish and pendientes:
                ids = [r['evento_id'] for r in pendientes]
                if isinstance(self.broker, BrokerLocal):
                    db.execute(
                        """UPDATE entregas SET estado='PENDIENTE', intentos=0, error=NULL
                           WHERE evento_id=ANY(%s) AND estado<>'PENDIENTE'""", (ids,),
                    )
                    for fila in db.execute('SELECT payload FROM outbox_eda WHERE evento_id=ANY(%s)', (ids,)):
                        self.broker.publicar_en(db, Evento.desde_dict(fila['payload']))
                    db.execute(
                        """UPDATE outbox_eda SET publicado_en=clock_timestamp(), intentos=intentos+1,
                           ultimo_error=NULL WHERE evento_id=ANY(%s)""", (ids,),
                    )
                else:
                    db.execute(
                        """UPDATE outbox_eda SET publicado_en=NULL, disponible_en=clock_timestamp()
                           WHERE evento_id=ANY(%s) AND publicado_en IS NOT NULL""", (ids,),
                    )
            historicas = db.execute(
                """SELECT count(*) AS cantidad FROM registros e
                   WHERE e.tipo=%s AND e.datos->>'solicitar_alerta'='true'
                   AND NOT EXISTS (SELECT 1 FROM registros a
                       WHERE a.tipo=%s AND a.punto_id=e.punto_id AND a.datos->>'evaluacion_id'=e.id)
                   AND NOT EXISTS (SELECT 1 FROM decisiones_eda d WHERE d.evaluacion_id=e.id)""",
                (EVALUADO, ALERTA),
            ).fetchone()['cantidad']
        return {'proyecciones_pendientes': pendientes, 'historicas_por_revisar': historicas}


class RelayOutbox:
    def __init__(self, outbox):
        self.outbox = outbox
        self.stop = Event()
        self.thread = Thread(target=self._run, name='eda-outbox', daemon=True)

    def iniciar(self):
        self.thread.start()

    def _run(self):
        ultimo = float('-inf')
        while not self.stop.is_set():
            try:
                if time.monotonic()-ultimo >= 5:
                    with self.outbox.repo.conexion() as db:
                        db.execute(
                            'INSERT INTO eda_relay_heartbeat(id,vista_en) VALUES(1,clock_timestamp()) '
                            'ON CONFLICT(id) DO UPDATE SET vista_en=excluded.vista_en'
                        )
                    ultimo = time.monotonic()
                broker = self.outbox.broker
                sesion = getattr(broker, 'sesion_publicacion', None)
                procesadas = 0
                with (sesion() if sesion else nullcontext(broker.publicar)) as enviar:
                    for _ in range(16):
                        if self.stop.is_set() or not self.outbox.publicar_uno(enviar):
                            break
                        procesadas += 1
                if not procesadas:
                    self.stop.wait(.5)
            except Exception as exc:
                log.error('outbox_no_disponible', extra={'error_tipo': type(exc).__name__})
                self.stop.wait(2)

    def cerrar(self):
        self.stop.set()
        self.thread.join(timeout=10)
