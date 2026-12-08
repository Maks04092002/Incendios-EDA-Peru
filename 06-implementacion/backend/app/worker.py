"""Ejecutar un consumidor RabbitMQ por proceso (apartado 07)."""
import argparse
import os

from app.infraestructura.composicion import construir
from app.infraestructura.proceso import interrupcion_sigterm


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('consumidor', choices=['persistencia', 'procesamiento', 'alertas'])
    args = parser.parse_args(argv)
    if os.getenv('APP_PROFILE') == 'operacional' and not os.getenv('RABBITMQ_CONSUMER_URL'):
        parser.error('Configura RABBITMQ_CONSUMER_URL para la cola asignada')
    sistema = construir(modo='rabbitmq')
    try:
        with interrupcion_sigterm():
            sistema.broker.consumir(args.consumidor, sistema.handlers[args.consumidor])
    except KeyboardInterrupt:
        pass
    finally:
        sistema.cerrar()


if __name__ == '__main__':
    main()
