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
