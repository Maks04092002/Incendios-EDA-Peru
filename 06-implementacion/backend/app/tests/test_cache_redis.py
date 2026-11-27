import hashlib
import json
import os
import time
import uuid

import pytest
from app.infraestructura.cache_redis import ConsultaConCache
from app.dominio.modelos import DETECTADO, EVALUADO

class Repo:
    def __init__(self): self.llamadas = 0
    def consultar(self, tipo, filtros, limite, offset):
        self.llamadas += 1
        return [{'id': str(self.llamadas)}]
    def obtener(self, tipo, id): return {'id': id}

class Cache:
    def __init__(self): self.valores = {}; self.ttl = None
    def get(self, k): return self.valores.get(k)
    def set(self, k, v, ex): self.valores[k] = v; self.ttl = ex

@pytest.fixture
def caso():
    repo, cache = Repo(), Cache()
    return repo, cache, ConsultaConCache(repo, cache, 'test', 15)

def test_hit_y_ttl(caso):
    r,c,a=caso
    assert a.consultar(DETECTADO, {}) == a.consultar(DETECTADO, {})
    assert r.llamadas == 1 and c.ttl == 15

def test_filtros_paginacion_aislados(caso):
    r,c,a=caso
    a.consultar(DETECTADO, {'sur':-15}); a.consultar(DETECTADO, {'sur':-16}); a.consultar(DETECTADO, {'sur':-16}, offset=100)
    assert r.llamadas == 3 and len(c.valores) == 3

def test_exportacion_y_evaluaciones_no_cacheadas(caso):
    r,c,a=caso
    a.consultar(DETECTADO, {}, 10001); a.consultar(EVALUADO, {}); a.consultar(EVALUADO, {})
    assert r.llamadas == 3 and not c.valores

def test_fallback(caso):
    r,c,a=caso
    def falla(*args, **kwargs): raise ConnectionError('sin redis')
    c.get=c.set=falla
    assert a.consultar(DETECTADO,{}) == [{'id':'1'}]

def test_expiracion_simulada(caso):
    r,c,a=caso
    a.consultar(DETECTADO,{}); c.valores.clear()
    assert a.consultar(DETECTADO,{}) == [{'id':'2'}]

def test_namespace(caso):
    r,c,a=caso
    a.consultar(DETECTADO,{})
    b=ConsultaConCache(r,c,'otro',15)
    assert b.consultar(DETECTADO,{}) == [{'id':'2'}]


@pytest.mark.skipif(not os.getenv('TEST_REDIS_URL'), reason='Configura TEST_REDIS_URL para Redis real')
def test_redis_real_hit_ttl_expiracion_y_clave_aislada():
    from redis import Redis

    cliente = Redis.from_url(os.environ['TEST_REDIS_URL'], socket_connect_timeout=1, socket_timeout=1)
    repo = Repo()
    namespace = 'pytest-' + uuid.uuid4().hex
    filtros = {'fuente': 'FIXTURE_DEMO'}
    normalizado = json.dumps([DETECTADO, filtros, 100, 0], sort_keys=True, separators=(',', ':'), allow_nan=False)
    clave = f'incendios:consulta:v1:{namespace}:' + hashlib.sha256(normalizado.encode()).hexdigest()
    cache = ConsultaConCache(repo, cliente, namespace, ttl=2)
    try:
        assert cliente.ping() is True
        cliente.delete(clave)
        assert not cliente.exists(clave)
        assert cache.consultar(DETECTADO, filtros) == [{'id': '1'}]
        assert repo.llamadas == 1
        assert cliente.ttl(clave) in (1, 2)
        assert cache.consultar(DETECTADO, filtros) == [{'id': '1'}]
        assert repo.llamadas == 1
        time.sleep(2.2)
        assert not cliente.exists(clave)
        assert cache.consultar(DETECTADO, filtros) == [{'id': '2'}]
        assert repo.llamadas == 2
    finally:
        cliente.delete(clave)
        cliente.close()
