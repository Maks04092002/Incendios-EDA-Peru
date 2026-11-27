"""Dos adaptadores del mismo puerto. Local: cola SQL; remoto: RabbitMQ."""
from dataclasses import asdict
import json, logging, time
from threading import Event, Thread
from app.dominio.modelos import Evento, DETECTADO, EVALUADO, ALERTA

log = logging.getLogger(__name__)
SUSCRIPCIONES = {'persistencia': (DETECTADO,EVALUADO,ALERTA), 'procesamiento':(DETECTADO,), 'alertas':(ALERTA,)}

class BrokerLocal:
    def __init__(self, repo): self.repo = repo
    def publicar(self, evento):
        Evento.desde_dict(asdict(evento))
        from psycopg.types.json import Jsonb
        data=Jsonb(asdict(evento))
        with self.repo.conexion() as db:
            for consumidor, tipos in SUSCRIPCIONES.items():
                if evento.tipo in tipos:
                    db.execute('INSERT INTO entregas(consumidor,evento_id,datos) VALUES(%s,%s,%s) ON CONFLICT(consumidor,evento_id) DO NOTHING',(consumidor,evento.id,data))
    def procesar_uno(self, handlers):
        # Bloqueo por fila evita que dos workers locales seleccionen la misma entrega.
        # Los efectos del handler son idempotentes; no implica atomicidad distribuida.
        with self.repo.conexion() as db:
            row=db.execute("SELECT * FROM entregas WHERE estado='PENDIENTE' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
            if not row: return False
            try:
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
    """Conexión por publicación: evita compartir BlockingConnection entre hilos.
    Requiere pika y broker configurado; la validación integral corresponde a 07.
    """
    def __init__(self,url): self.url=url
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
        import pika
        Evento.desde_dict(asdict(evento))
        conn=pika.BlockingConnection(pika.URLParameters(self.url))
        try:
            ch=conn.channel(); self.topologia(ch); ch.confirm_delivery()
            ch.basic_publish(exchange='incendios.eventos',routing_key=evento.tipo,body=json.dumps(asdict(evento),allow_nan=False).encode(),properties=pika.BasicProperties(delivery_mode=2,content_type='application/json',message_id=evento.id,correlation_id=evento.correlacion_id),mandatory=True)
        finally:
            if conn.is_open:
                conn.close()
    def consumir(self, nombre, handler):
        import pika
        # Recuperar interrupciones de transporte sin ocultar errores de
        # autenticación, permisos o declaración de la topología.
        recuperables = (pika.exceptions.AMQPHeartbeatTimeout,
                        pika.exceptions.StreamLostError,
                        pika.exceptions.AMQPConnectionError)
        permanentes = (pika.exceptions.AuthenticationError,
                       pika.exceptions.ProbableAuthenticationError,
                       pika.exceptions.ProbableAccessDeniedError,
                       pika.exceptions.ConnectionClosedByBroker,
                       pika.exceptions.IncompatibleProtocolError)
        while True:
            conn = None
            try:
                params = pika.URLParameters(self.url)
                params.blocked_connection_timeout = 30
                conn = pika.BlockingConnection(params)
                ch = conn.channel()
                self.topologia(ch)
                ch.basic_qos(prefetch_count=1)

                def callback(channel, method, props, body):
                    for intento in range(3):
                        try:
                            e = Evento.desde_dict(json.loads(body))
                            handler(e)
                        except Exception as exc:
                            log.warning('Consumidor %s intento %s: %s',
                                        nombre, intento + 1, type(exc).__name__)
                            if intento < 2:
                                time.sleep(.25 * (intento + 1))
                        else:
                            # Un fallo de ACK es de transporte, no del handler.
                            channel.basic_ack(method.delivery_tag)
                            return
                    channel.basic_nack(method.delivery_tag, requeue=False)

                cola = f'incendios.{nombre}'
                ch.basic_consume(queue=cola, on_message_callback=callback)
                print(f'[RabbitMQ] Consumidor {nombre} activo en {cola}', flush=True)
                ch.start_consuming()
                return
            except KeyboardInterrupt:
                print(f'[RabbitMQ] Consumidor {nombre} detenido.', flush=True)
                return
            except permanentes:
                raise
            except recuperables as exc:
                print(f'[RabbitMQ] {nombre}: {type(exc).__name__}. Reconectando en 5 s...', flush=True)
            finally:
                if conn is not None and conn.is_open:
                    try:
                        conn.close()
                    except pika.exceptions.AMQPError:
                        log.warning('La conexión se cerró durante la limpieza de %s', nombre)
            time.sleep(5)
