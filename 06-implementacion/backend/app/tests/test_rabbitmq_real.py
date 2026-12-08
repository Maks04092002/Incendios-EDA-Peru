"""Usa un servidor AMQP explícitamente reservado para integración."""
import json
import os
from urllib.parse import urlsplit
from uuid import uuid4

import pika
import pytest


def test_rabbitmq_confirma_reentrega_y_dlq():
    url = os.getenv('TEST_RABBITMQ_URL')
    if not url:
        pytest.skip('Se requiere TEST_RABBITMQ_URL de laboratorio')
    destino = urlsplit(url)
    assert destino.hostname == '127.0.0.1' and destino.path.startswith(('/ci_', '/f3_'))
    nombre = 'prueba.' + uuid4().hex
    dlq = nombre + '.dlq'
    exchange = nombre + '.fallidos'
    params = pika.URLParameters(url)
    with pika.BlockingConnection(params) as conexion:
        ch = conexion.channel()
        try:
            ch.exchange_declare(exchange, exchange_type='fanout', durable=True)
            ch.queue_declare(dlq, durable=True)
            ch.queue_bind(dlq, exchange)
            ch.queue_declare(nombre, durable=True, arguments={'x-dead-letter-exchange':exchange})
            ch.confirm_delivery()
            ch.basic_publish('', nombre, b'{"fixture":"eda"}', mandatory=True)
            uno, _, _ = ch.basic_get(nombre)
            assert uno and not uno.redelivered
            ch.basic_nack(uno.delivery_tag, requeue=True)
            dos, _, _ = ch.basic_get(nombre)
            assert dos and dos.redelivered
            ch.basic_nack(dos.delivery_tag, requeue=False)
            for _ in range(60):
                recibido, prop, body = ch.basic_get(dlq)
                if recibido:
                    break
                conexion.sleep(.05)
            assert recibido and json.loads(body) == {'fixture':'eda'}
            assert prop.headers['x-death'][0]['reason'] == 'rejected'
            ch.basic_ack(recibido.delivery_tag)
        finally:
            if ch.is_open:
                ch.queue_delete(nombre)
                ch.queue_delete(dlq)
                ch.exchange_delete(exchange)
