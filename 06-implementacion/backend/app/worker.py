"""Ejecutar un consumidor RabbitMQ por proceso (apartado 07)."""
import argparse
from app.infraestructura.composicion import construir

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('consumidor',choices=['persistencia','procesamiento','alertas']); args=p.parse_args()
    s=construir(modo='rabbitmq')
    s.broker.consumir(args.consumidor,s.handlers[args.consumidor])
