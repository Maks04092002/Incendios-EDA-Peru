"""Operaciones EDA locales con acceso al esquema de la aplicación."""
import argparse
import json
import os
import time
from .adaptadores.correo import ConfigCorreo, TransporteSMTP
from .infraestructura.cola_correo import ColaCorreo
from pathlib import Path
from .infraestructura.territorio import importar_anp
from .infraestructura.postgres_repo import PostgresRepository
from .infraestructura.provisionamiento import permisos_runtime
from .infraestructura.proceso import interrupcion_sigterm
from .infraestructura.seguridad import hash_password
from .infraestructura.broker import RabbitMQPublisher
from .infraestructura.composicion import construir
from .infraestructura.outbox import RelayOutbox
from .infraestructura.vigilancia import Vigilancia


def main():
    parser = argparse.ArgumentParser()
    comandos = parser.add_subparsers(dest='accion', required=True)
    revision = comandos.add_parser('reevaluar')
    for campo in ('punto', 'revision', 'actor', 'motivo'):
        revision.add_argument(campo)
    diagnostico = comandos.add_parser('reconciliar')
    diagnostico.add_argument('--reenviar-evento')
    comandos.add_parser('relay')
    comandos.add_parser('vigilar')
    comandos.add_parser('enviar-correo')
    comandos.add_parser('estado-correo')
    migrar = comandos.add_parser('migrar')
    migrar.add_argument('--rol-runtime')
    migrar.add_argument('--bootstrap-admin', action='store_true')
    comandos.add_parser('provisionar-rabbitmq')
    importar = comandos.add_parser('importar-anp')
    importar.add_argument('geojson', type=Path)
    importar.add_argument('metadatos', type=Path)
    args = parser.parse_args()
    if args.accion == 'importar-anp':
        repo = PostgresRepository(os.environ['MIGRATION_DATABASE_URL'], os.getenv('DB_SCHEMA', 'incendios'), migrar=False)
        try:
            print(json.dumps(importar_anp(repo, args.geojson, args.metadatos), ensure_ascii=False))
        finally:
            repo.cerrar()
        return
    if args.accion == 'migrar':
        repo = PostgresRepository(os.getenv('MIGRATION_DATABASE_URL'), os.getenv('DB_SCHEMA','incendios'))
        try:
            if args.bootstrap_admin and not repo.usuario('admin'):
                password = os.getenv('ADMIN_PASSWORD', '')
                if not 12 <= len(password) <= 128:
                    parser.error('Configura ADMIN_PASSWORD para el bootstrap')
                repo.crear_usuario('admin', hash_password(password), 'admin', inicial=True)
            if args.rol_runtime:
                permisos_runtime(repo, args.rol_runtime)
        finally:
            repo.cerrar()
        return
    if args.accion == 'provisionar-rabbitmq':
        import pika
        url = os.getenv('RABBITMQ_PROVISION_URL')
        if not url:
            parser.error('Configura RABBITMQ_PROVISION_URL')
        with pika.BlockingConnection(pika.URLParameters(url)) as conn:
            RabbitMQPublisher.topologia(conn.channel())
        return
    if args.accion in ('enviar-correo', 'estado-correo'):
        config = ConfigCorreo.desde_entorno() if args.accion == 'enviar-correo' else None
        if args.accion == 'enviar-correo' and config is None:
            parser.error('El correo está desactivado')
        repo = PostgresRepository(os.environ['DATABASE_URL'], os.getenv('DB_SCHEMA', 'incendios'), migrar=False)
        try:
            cola = ColaCorreo(repo, config.destinos if config else ())
            if config is None:
                print(json.dumps(cola.resumen()))
            else:
                transporte = TransporteSMTP(config)
                with interrupcion_sigterm():
                    while True:
                        if not cola.procesar_uno(transporte):
                            time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            repo.cerrar()
        return
    sistema = construir()
    try:
        if args.accion == 'reevaluar':
            print(sistema.outbox.reevaluar(args.punto, args.revision, args.actor, args.motivo))
        elif args.accion == 'reconciliar':
            print(json.dumps(sistema.outbox.reconciliar(bool(args.reenviar_evento), args.reenviar_evento), default=str))
        elif args.accion == 'vigilar':
            vigilancia = Vigilancia(sistema)
            try:
                with interrupcion_sigterm():
                    vigilancia.iniciar()
                    vigilancia.esperar()
            finally:
                vigilancia.cerrar()
        else:
            relay = RelayOutbox(sistema.outbox)
            try:
                with interrupcion_sigterm():
                    relay.iniciar()
                    relay.stop.wait()
            finally:
                if relay.thread.ident is not None:
                    relay.cerrar()
    except KeyboardInterrupt:
        pass
    finally:
        sistema.cerrar()


if __name__ == '__main__':
    main()
