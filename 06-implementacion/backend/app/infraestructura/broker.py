"""Dos adaptadores del mismo puerto. Local: cola SQL; remoto: RabbitMQ."""
from dataclasses import asdict
from contextlib import contextmanager
import json, logging, time
from threading import Event, Thread
import os
from app.dominio.modelos import Evento, DETECTADO, EVALUADO, ALERTA

log = logging.getLogger(__name__)
SUSCRIPCIONES = {'persistencia': (DETECTADO,EVALUADO,ALERTA), 'procesamiento':(DETECTADO,), 'alertas':(ALERTA,)}

class BrokerLocal:
    def __init__(self, repo): self.repo = repo
    def publicar(self, evento):
        with self.repo.conexion() as db:
            self.publicar_en(db, evento)

    @staticmethod
    def publicar_en(db, evento):
        Evento.desde_dict(asdict(evento))
        from psycopg.types.json import Jsonb
        data = Jsonb(asdict(evento))
        for consumidor, tipos in SUSCRIPCIONES.items():
            if evento.tipo in tipos:
                db.execute(
                    'INSERT INTO entregas(consumidor,evento_id,datos) VALUES(%s,%s,%s) '
                    'ON CONFLICT(consumidor,evento_id) DO NOTHING',
                    (consumidor, evento.id, data),
                )

    def procesar_uno(self, handlers):
        # Un savepoint revierte un manejador parcial sin perder el bloqueo de la entrega.
        with self.repo.transaccion_entrega() as db:
            row=db.execute("SELECT * FROM entregas WHERE estado='PENDIENTE' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
            if not row: return False
            try:
                with db.transaction():
                    handlers[row['consumidor']](Evento.desde_dict(row['datos']))
                estado,error='PROCESADO',None
            except Exception as exc:
                estado='FALLIDO' if row['intentos']+1>=3 else 'PENDIENTE'
                error=type(exc).__name__
                log.warning('Entrega local %s: %s',row['evento_id'],error)
            db.execute('UPDATE entregas SET estado=%s,intentos=intentos+1,error=%s WHERE id=%s',(estado,error,row['id']))
        return True
    def resumen(self):
        with self.repo.conexion() as db:
            return {r['estado']:r['cantidad'] for r in db.execute('SELECT estado,count(*) AS cantidad FROM entregas GROUP BY estado')}

class WorkerLocal:
    def __init__(self, broker, handlers):
        self.broker,self.handlers=broker,handlers
        self.stop=Event(); self.thread=Thread(target=self.run,daemon=True)
    def run(self):
        while not self.stop.is_set():
            try:
                if not self.broker.procesar_uno(self.handlers): self.stop.wait(.15)
            except Exception:
                log.exception('Error del worker local'); self.stop.wait(1)
    def iniciar(self): self.thread.start()
    def cerrar(self): self.stop.set(); self.thread.join(timeout=10)

class RabbitMQPublisher:
    """Sesión de publicación por ráfaga, propiedad exclusiva del hilo llamador."""
    def __init__(self, url, declarar=True, consumidor_url=None, health_url=None):
        self.url = url
        self.declarar = declarar
        self.consumidor_url = consumidor_url or url
        self.health_url = health_url or url
    @staticmethod
    def topologia(ch):
        ch.exchange_declare(exchange='incendios.eventos', exchange_type='topic', durable=True)
        ch.exchange_declare(exchange='incendios.fallidos', exchange_type='fanout', durable=True)
        ch.queue_declare(queue='incendios.fallidos', durable=True)
        ch.queue_bind(queue='incendios.fallidos',exchange='incendios.fallidos')
        for consumidor,tipos in SUSCRIPCIONES.items():
            cola=f'incendios.{consumidor}'
            ch.queue_declare(queue=cola,durable=True,arguments={'x-dead-letter-exchange':'incendios.fallidos'})
            for tipo in tipos: ch.queue_bind(queue=cola,exchange='incendios.eventos',routing_key=tipo)
    def publicar(self, evento):
        with self.sesion_publicacion() as enviar:
            enviar(evento)

    @contextmanager
    def sesion_publicacion(self):
        import pika
        conn = ch = None

        def cerrar():
            if conn is not None and conn.is_open:
                try:
                    conn.close()
                except pika.exceptions.AMQPError:
                    log.warning('No se pudo cerrar limpiamente la conexión de publicación AMQP')

        def enviar(evento):
            nonlocal conn, ch
            cuerpo = asdict(evento)
            Evento.desde_dict(cuerpo)
            try:
                if conn is None or not conn.is_open or ch is None or not ch.is_open:
                    cerrar()
                    params = pika.URLParameters(self.url)
                    params.blocked_connection_timeout = min(params.blocked_connection_timeout or 15, 15)
                    conn = pika.BlockingConnection(params)
                    ch = conn.channel()
                    if self.declarar:
                        self.topologia(ch)
                    ch.confirm_delivery()
                ch.basic_publish(
                    exchange='incendios.eventos', routing_key=evento.tipo,
                    body=json.dumps(cuerpo, allow_nan=False).encode(),
                    properties=pika.BasicProperties(delivery_mode=2, content_type='application/json',
                                                    message_id=evento.id, correlation_id=evento.correlacion_id),
                    mandatory=True,
                )
            except Exception:
                cerrar()
                conn = ch = None
                raise

        try:
            yield enviar
        finally:
            cerrar()
    def diagnostico(self):
        import pika
        params = pika.URLParameters(self.health_url)
        params.socket_timeout = min(params.socket_timeout or 1.5, 1.5)
        params.stack_timeout = min(params.stack_timeout or 2.5, 2.5)
        params.connection_attempts = 1
        params.blocked_connection_timeout = 2
        with pika.BlockingConnection(params) as conn:
            ch = conn.channel()
            ch.exchange_declare(exchange='incendios.eventos', passive=True)
            resultado = {}
            for rol in (*SUSCRIPCIONES, 'fallidos'):
                info = ch.queue_declare(queue=f'incendios.{rol}', passive=True).method
                resultado[rol] = {'pendientes': info.message_count, 'consumidores': info.consumer_count}
            return resultado

    def consumir(self, nombre, handler):
        import pika
        prefetch = int(os.getenv('RABBITMQ_PREFETCH', '1'))
        if not 1 <= prefetch <= 16:
            raise ValueError('RABBITMQ_PREFETCH debe estar entre 1 y 16')
        # Recuperar interrupciones de transporte sin ocultar errores de
        # autenticación, permisos o declaración de la topología.
        recuperables = (pika.exceptions.AMQPHeartbeatTimeout,
                        pika.exceptions.StreamLostError,
                        pika.exceptions.AMQPConnectionError)
        permanentes = (pika.exceptions.AuthenticationError,
                       pika.exceptions.ProbableAuthenticationError,
                       pika.exceptions.ProbableAccessDeniedError)
        estuvo_activo = False
        eof_reconexion = 0
        while True:
            conn = None
            try:
                params = pika.URLParameters(self.consumidor_url)
                params.blocked_connection_timeout = 30
                conn = pika.BlockingConnection(params)
                ch = conn.channel()
                if self.declarar:
                    self.topologia(ch)
                ch.basic_qos(prefetch_count=prefetch)

                def callback(channel, method, props, body):
                    e = None
                    for intento in range(3):
                        try:
                            e = Evento.desde_dict(json.loads(body))
                            handler(e)
                        except Exception as exc:
                            log.warning('Consumidor %s intento %s: %s',
                                        nombre, intento + 1, type(exc).__name__,
                                        extra={'consumidor': nombre, 'intento': intento + 1,
                                               'evento_id': getattr(e,'id',None),
                                               'correlacion_id': getattr(e,'correlacion_id',None),
                                               'error_tipo': type(exc).__name__})
                            if intento < 2:
                                time.sleep(.25 * (intento + 1))
                        else:
                            # Un fallo de ACK es de transporte, no del handler.
                            channel.basic_ack(method.delivery_tag)
                            return
                    channel.basic_nack(method.delivery_tag, requeue=False)

                cola = f'incendios.{nombre}'
                ch.basic_consume(queue=cola, on_message_callback=callback)
                estuvo_activo = True
                eof_reconexion = 0
                print(f'[RabbitMQ] Consumidor {nombre} activo en {cola}', flush=True)
                ch.start_consuming()
                return
            except KeyboardInterrupt:
                print(f'[RabbitMQ] Consumidor {nombre} detenido.', flush=True)
                return
            except pika.exceptions.ConnectionClosedByBroker as exc:
                if exc.reply_code != 320:
                    raise
                log.warning('broker_reconexion_por_cierre', extra={'consumidor': nombre, 'error_tipo': type(exc).__name__})
            except permanentes:
                raise
            except pika.exceptions.IncompatibleProtocolError as exc:
                # Pika deduce incompatibilidad si el broker reinicia tras aceptar
                # TCP y cierra el transporte antes de negociar AMQP.
                if (not estuvo_activo or eof_reconexion >= 6
                        or not isinstance(exc.__cause__, pika.exceptions.StreamLostError)):
                    raise
                eof_reconexion += 1
                log.warning('broker_reconexion_eof_pre_negociacion',
                            extra={'consumidor': nombre, 'intento': eof_reconexion})
            except recuperables as exc:
                print(f'[RabbitMQ] {nombre}: {type(exc).__name__}. Reconectando en 5 s...', flush=True)
            finally:
                if conn is not None and conn.is_open:
                    try:
                        conn.close()
                    except pika.exceptions.AMQPError:
                        log.warning('La conexión se cerró durante la limpieza de %s', nombre)
            time.sleep(5)
