import json
from dataclasses import asdict
from types import SimpleNamespace

import pika

from app.adaptadores.fuentes import FixtureSatelitalAdapter
from app.dominio.modelos import Evento, Observacion, DETECTADO
from app.infraestructura import broker
from app.infraestructura.broker import RabbitMQPublisher


class Canal:
    def __init__(self, callback=None, body=None):
        self.callback, self.body = callback, body
        self.acks, self.nacks, self.bindings, self.declarations = [], [], [], []
    def exchange_declare(self, **kwargs): self.declarations.append(('exchange', kwargs))
    def queue_declare(self, **kwargs): self.declarations.append(('queue', kwargs))
    def queue_bind(self, **kwargs): self.bindings.append(kwargs)
    def basic_qos(self, **kwargs): self.qos = kwargs
    def basic_consume(self, queue, on_message_callback): self.callback = on_message_callback
    def basic_ack(self, delivery_tag): self.acks.append(delivery_tag)
    def basic_nack(self, delivery_tag, requeue): self.nacks.append((delivery_tag, requeue))
    def start_consuming(self):
        if self.body is not None:
            self.callback(self, SimpleNamespace(delivery_tag=7), None, self.body)


class Conexion:
    def __init__(self, channel): self.channel_actual, self.is_open, self.closed = channel, True, False
    def channel(self): return self.channel_actual
    def close(self): self.is_open, self.closed = False, True


def evento_demo():
    observacion = Observacion.normalizar(FixtureSatelitalAdapter().obtener(1)[0], 'FIXTURE_DEMO', 'VIIRS_DEMO')
    return Evento.crear(DETECTADO, observacion.id, observacion.datos())


def test_topologia_declara_exchange_colas_durables_y_dead_letter():
    channel = Canal()
    RabbitMQPublisher.topologia(channel)
    exchanges = [x[1]['exchange'] for x in channel.declarations if x[0] == 'exchange']
    queues = {x[1]['queue']: x[1] for x in channel.declarations if x[0] == 'queue'}
    assert exchanges == ['incendios.eventos', 'incendios.fallidos']
    assert set(queues) == {'incendios.fallidos', 'incendios.persistencia', 'incendios.procesamiento', 'incendios.alertas'}
    assert queues['incendios.persistencia']['arguments']['x-dead-letter-exchange'] == 'incendios.fallidos'
    assert len(channel.bindings) == 6


def test_consumidor_reconecta_ante_fallo_transitorio(monkeypatch):
    llamadas = []
    def connect(_params):
        llamadas.append(True)
        if len(llamadas) == 1:
            raise pika.exceptions.AMQPConnectionError('offline temporal')
        return Conexion(Canal())
    monkeypatch.setattr(pika, 'BlockingConnection', connect)
    monkeypatch.setattr(broker.time, 'sleep', lambda _seconds: None)
    RabbitMQPublisher('amqp://incendios:demo@localhost/%2F').consumir('persistencia', lambda _evento: None)
    assert len(llamadas) == 2


def test_consumidor_recupera_eof_pre_negociacion_despues_de_servicio_activo(monkeypatch):
    class Cerrado(Canal):
        def start_consuming(self):
            raise pika.exceptions.ConnectionClosedByBroker(320, 'Reinicio controlado')

    conexiones = iter([Conexion(Cerrado()), None, Conexion(Canal())])
    intentos = []

    def conectar(_):
        intentos.append(True)
        conexion = next(conexiones)
        if conexion is None:
            raise pika.exceptions.IncompatibleProtocolError('EOF') from pika.exceptions.StreamLostError('EOF')
        return conexion

    monkeypatch.setattr(pika, 'BlockingConnection', conectar)
    monkeypatch.setattr(broker.time, 'sleep', lambda _seconds: None)
    RabbitMQPublisher('amqp://incendios:demo@localhost/%2F').consumir('persistencia', lambda _evento: None)
    assert len(intentos) == 3


def test_consumidor_confirma_solo_si_handler_finaliza(monkeypatch):
    event = evento_demo()
    body = json.dumps(asdict(event)).encode()
    channel = Canal(body=body)
    connection = Conexion(channel)
    monkeypatch.setattr(pika, 'BlockingConnection', lambda _params: connection)
    publisher = RabbitMQPublisher('amqp://incendios:demo@localhost/%2F')
    recibidos = []
    publisher.consumir('persistencia', recibidos.append)
    assert len(recibidos) == 1
    assert channel.acks == [7]
    assert channel.nacks == []
    assert connection.closed


def test_consumidor_envia_a_dead_letter_despues_de_tres_fallos(monkeypatch):
    body = json.dumps(asdict(evento_demo())).encode()
    channel = Canal(body=body)
    connection = Conexion(channel)
    monkeypatch.setattr(pika, 'BlockingConnection', lambda _params: connection)
    monkeypatch.setattr(broker.time, 'sleep', lambda _seconds: None)
    intentos = []
    def falla(_evento):
        intentos.append(True)
        raise RuntimeError('fallo simulado')
    RabbitMQPublisher('amqp://incendios:demo@localhost/%2F').consumir('persistencia', falla)
    assert len(intentos) == 3
    assert channel.acks == []
    assert channel.nacks == [(7, False)]
