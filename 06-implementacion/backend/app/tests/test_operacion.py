from fastapi.testclient import TestClient
from app.tests.test_sistema import sistema_pg
from app.adaptadores.api import crear_app


def test_sondas_locales_y_cache_degradada(sistema_pg, monkeypatch):
    s = sistema_pg

    class RedisNoDisponible:
        def ping(self):
            raise ConnectionError('detalle privado de prueba')

    s.operacion.cache = RedisNoDisponible()
    with TestClient(crear_app(s)) as client:
        assert client.get('/api/live').json() == {'estado': 'vivo'}
        ready = client.get('/api/ready')
        assert ready.status_code == 200 and ready.json()['estado'] == 'degradado'
        assert 'detalle privado' not in ready.text
        assert client.get('/api/admin/metricas').status_code == 401
        monkeypatch.setattr(s.repo, 'salud', lambda: False)
        assert client.get('/api/ready').status_code == 503
        assert client.get('/api/live').status_code == 200
