"""Ejecutar un consumidor RabbitMQ por proceso (apartado 07)."""
import argparse

from app.infraestructura.composicion import construir


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('consumidor', choices=['persistencia', 'procesamiento', 'alertas'])
    args = parser.parse_args(argv)
    sistema = construir(modo='rabbitmq')
    sistema.broker.consumir(args.consumidor, sistema.handlers[args.consumidor])


if __name__ == '__main__':
    main()
