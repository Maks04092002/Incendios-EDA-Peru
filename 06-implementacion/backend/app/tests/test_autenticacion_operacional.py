import json
import secrets

import jwt
import pytest
from fastapi.testclient import TestClient
from app.adaptadores.api import crear_app
from app.infraestructura.seguridad import JWTService
from app.tests.test_sistema import sistema_pg


def test_rotacion_y_perfil_operacional(monkeypatch):
    monkeypatch.setenv('APP_PROFILE', 'operacional')
    monkeypatch.delenv('JWT_KEYS', raising=False)
    monkeypatch.delenv('JWT_ACTIVE_KID', raising=False)
    with pytest.raises(RuntimeError):
        JWTService.desde_entorno()
    vieja, nueva = secrets.token_hex(32), secrets.token_hex(32)
    a = JWTService(vieja, {'a':vieja}, 'a', operacional=True)
    token = a.emitir('operador', 3)
    monkeypatch.setenv('JWT_KEYS', json.dumps({'a':vieja, 'b':nueva}))
    monkeypatch.setenv('JWT_ACTIVE_KID', 'b')
    b = JWTService.desde_entorno()
    assert b.claims(token)['sv'] == 3
    assert jwt.get_unverified_header(b.emitir('operador'))['kid'] == 'b'
    solo_nueva = JWTService(nueva, {'b':nueva}, 'b', operacional=True)
    with pytest.raises(jwt.InvalidTokenError):
        solo_nueva.validar(token)


def test_limite_compartido_por_origen_sin_bloquear_cuenta(sistema_pg):
    s = sistema_pg
    s.limite_login.maximo = 2
    s.limite_login.ventana = 600
    for host in ('192.0.2.10', '192.0.2.10'):
        assert s.limite_login.intentar(host) == 0
    from app.infraestructura.seguridad import LimiteLogin
    replica = LimiteLogin(s.repo)
    replica.maximo = 2
    replica.ventana = 600
    assert replica.intentar('192.0.2.10') > 0
    assert replica.intentar('192.0.2.20') == 0
    assert replica.origen('2001:db8:1::2') == replica.origen('2001:db8:1::99')


def test_revocacion_inmediata_y_respuesta_429(sistema_pg):
    s = sistema_pg
    s.limite_login.maximo = 2
    s.limite_login.ventana = 600
    clave = {'usuario':'admin','password':'Prueba-local-2026'}
    from app.infraestructura.composicion import construir
    replica = construir(s.repo.dsn, jwt_secret=s.jwt.clave, modo='local', schema=s.repo.schema)
    with TestClient(crear_app(s)) as client, TestClient(crear_app(replica)) as otro:
        res = client.post('/api/auth/login', json=clave)
        h = {'Authorization': 'Bearer '+res.json()['access_token']}
        assert otro.get('/api/puntos-calor', headers=h).status_code == 200
        assert client.post('/api/admin/usuarios/admin/revocar-sesiones', headers=h).status_code == 204
        assert otro.get('/api/puntos-calor', headers=h).status_code == 401
        assert client.post('/api/auth/login', json=clave).status_code == 200
        limit = client.post('/api/auth/login', json=clave)
        assert limit.status_code == 429 and int(limit.headers['Retry-After']) > 0
