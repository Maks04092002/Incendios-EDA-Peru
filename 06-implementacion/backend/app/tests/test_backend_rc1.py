import csv
import io
import os
import secrets
import signal
from dataclasses import asdict

from fastapi.testclient import TestClient
from psycopg import OperationalError
import pytest

from app.adaptadores.api import crear_app
from app.dominio.modelos import DETECTADO, Evento
from app.infraestructura.composicion import construir
from app.infraestructura.proceso import interrupcion_sigterm
from app.tests.test_outbox import entrada_alta
from app.tests.test_sistema import sistema_pg


def test_cola_comparte_pool_unico_y_revierte_manejador_parcial(sistema_pg, monkeypatch):
    monkeypatch.setenv('DB_POOL_MAX', '1')
    replica = construir(sistema_pg.repo.dsn, modo='local', schema=sistema_pg.repo.schema)
    try:
        entrada = entrada_alta()
        replica.broker.publicar(entrada)

        def persistencia_fallida(evento):
            replica.repo.guardar_evento(evento)
            raise ValueError('error posterior a escribir')

        assert replica.broker.procesar_uno({**replica.handlers, 'persistencia': persistencia_fallida})
        assert replica.repo.obtener(DETECTADO, entrada.datos['id']) is None
        assert replica.broker.procesar_uno(replica.handlers)
        assert replica.repo.obtener(DETECTADO, entrada.datos['id']) is not None
        while replica.broker.procesar_uno(replica.handlers):
            pass
        assert 'FALLIDO' not in replica.broker.resumen()
        assert replica.broker.resumen()['PROCESADO'] >= 3
    finally:
        replica.cerrar()


def test_promocion_exige_sesion_nueva_en_otra_instancia(sistema_pg):
    s = sistema_pg
    replica = construir(s.repo.dsn, jwt_secret=s.jwt.clave, modo='local', schema=s.repo.schema)
    try:
        with TestClient(crear_app(s)) as api, TestClient(crear_app(replica)) as otra:
            admin = {'Authorization': 'Bearer ' + s.jwt.emitir('admin')}
            acceso = {'usuario': 'operador-rc1', 'password': secrets.token_urlsafe(20)}
            assert api.post('/api/admin/usuarios', json=acceso, headers=admin).status_code == 201
            anterior = otra.post('/api/auth/login', json=acceso).json()['access_token']
            h = {'Authorization': 'Bearer ' + anterior}
            assert otra.get('/api/admin/metricas', headers=h).status_code == 403
            assert api.patch('/api/admin/usuarios/operador-rc1', headers=admin,
                             json={'rol': 'admin', 'activo': True}).status_code == 200
            assert otra.get('/api/admin/metricas', headers=h).status_code == 401
            nuevo = otra.post('/api/auth/login', json=acceso).json()['access_token']
            assert otra.get('/api/admin/metricas', headers={'Authorization': 'Bearer ' + nuevo}).status_code == 200
    finally:
        replica.cerrar()


def test_errores_http_no_devuelven_credenciales(sistema_pg, monkeypatch):
    with TestClient(crear_app(sistema_pg)) as api:
        invalida = secrets.token_urlsafe(25)
        respuesta = api.post('/api/auth/login', json=[{'password': invalida}])
        assert respuesta.status_code == 422 and invalida not in respuesta.text

        def falla(_):
            raise OperationalError(invalida)

        monkeypatch.setattr(sistema_pg.repo, 'sesion_usuario', falla)
        h = {'Authorization': 'Bearer ' + sistema_pg.jwt.emitir('admin')}
        respuesta = api.get('/api/puntos-calor', headers=h)
        assert respuesta.status_code == 503 and invalida not in respuesta.text


def test_exportacion_neutraliza_texto_y_conserva_numeros(sistema_pg, monkeypatch):
    filas = [{'id': '=1+1', 'fuente': '\tentidad', 'producto': '  +1', 'confianza': 'n',
              'latitud': -15.181379999999933, 'longitud': -71,
              'fecha': '2026-12-07T05:00:00+00:00', 'brillo': None, 'frp': None}]
    monkeypatch.setattr(sistema_pg.consulta, 'ejecutar', lambda *args: filas)
    with TestClient(crear_app(sistema_pg)) as api:
        h = {'Authorization': 'Bearer ' + sistema_pg.jwt.emitir('admin')}
        respuesta = api.get('/api/puntos-calor/exportar', headers=h)
        assert respuesta.status_code == 200
        assert respuesta.content.startswith(b'\xef\xbb\xbfsep=;\r\n')
        fila = next(csv.DictReader(io.StringIO(respuesta.text.split('\n', 1)[1]), delimiter=';'))
        assert [fila[k] for k in ('id', 'fuente', 'producto', 'confianza', 'latitud', 'longitud', 'frp')] == [
            "'=1+1", "'\tentidad", "'  +1", 'Nominal', '-15.18138', '-71.00000', 'N/A',
        ]


def test_documentacion_queda_fuera_del_perfil_operacional(sistema_pg, monkeypatch):
    monkeypatch.setenv('APP_PROFILE', 'operacional')
    with TestClient(crear_app(sistema_pg)) as api:
        for ruta in ('/openapi.json', '/docs', '/redoc'):
            assert api.get(ruta).status_code == 404
        assert api.get('/api/live').status_code == 200


def test_validacion_rechaza_parametros_fuera_de_rango(sistema_pg):
    with TestClient(crear_app(sistema_pg)) as api:
        h = {'Authorization': 'Bearer ' + sistema_pg.jwt.emitir('admin')}
        for ruta in ('/api/puntos-calor?offset=9223372036854775808',
                     '/api/alertas?punto_id=%00', '/api/evaluaciones?punto_ids=%00',
                     '/api/puntos-calor?fuente=%00',
                     '/api/puntos-calor?desde=0001-01-01T00%3A00%3A00%2B01%3A00'):
            assert api.get(ruta, headers=h).status_code == 422


def test_cierre_ordenado_lifespan(sistema_pg, monkeypatch):
    monkeypatch.setenv('DB_SCHEMA', sistema_pg.repo.schema)
    monkeypatch.setenv('BROKER_MODE', 'local')
    monkeypatch.setenv('DB_POOL_MAX', '1')
    monkeypatch.setenv('VIGILANCIA_AUTOMATICA', '0')
    monkeypatch.setenv('DATABASE_URL', sistema_pg.repo.dsn)
    monkeypatch.setenv('REDIS_URL', os.environ.get('TEST_REDIS_URL', ''))
    app = crear_app()
    with TestClient(app) as api:
        assert api.get('/api/ready').status_code == 200
        assert app.state.worker_eda.thread.is_alive()
    assert not app.state.worker_eda.thread.is_alive()
    assert app.state.sistema.repo.pool.closed


def test_sigterm_se_convierte_en_interrupcion_y_restaura_handler():
    anterior = signal.getsignal(signal.SIGTERM)
    try:
        with interrupcion_sigterm():
            signal.raise_signal(signal.SIGTERM)
    except KeyboardInterrupt:
        assert signal.getsignal(signal.SIGTERM) == anterior
    else:
        raise AssertionError('SIGTERM debe interrumpir el comando')


def test_evento_v1_exige_instante_con_zona_horaria():
    sobre = asdict(entrada_alta())
    sobre['ocurrido_en'] = '2026-12-02T10:00:00'
    with pytest.raises(ValueError, match='zona horaria'):
        Evento.desde_dict(sobre)
