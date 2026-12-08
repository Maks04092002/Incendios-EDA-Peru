from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, Lock
from time import sleep

from app.dominio.modelos import DETECTADO
from app.infraestructura.cache_redis import ConsultaConCache
from app.infraestructura.postgres_repo import PostgresRepository
from app.infraestructura.vigilancia import Vigilancia
from app.tests.test_sistema import sistema_pg
import pytest


def test_fallos_sql_no_contaminan_siguiente_prestamo(sistema_pg, monkeypatch):
    monkeypatch.setenv('DB_POOL_MAX', '2')
    repo = PostgresRepository(sistema_pg.repo.dsn, sistema_pg.repo.schema, migrar=False)
    try:
        with repo.conexion() as db:
            first = db.execute('select pg_backend_pid() as pid').fetchone()['pid']
        with pytest.raises(RuntimeError):
            with repo.conexion() as db:
                db.execute('update configuracion set alertas_demo=true where id=1')
                raise RuntimeError('forzar rollback')
        with repo.conexion() as db:
            assert db.execute('select pg_backend_pid() as pid').fetchone()['pid'] == first
            assert not db.execute('select alertas_demo from configuracion where id=1').fetchone()['alertas_demo']
    finally:
        repo.cerrar()


def test_rafaga_frio_hace_una_lectura_mientras_redis_responde():
    barrera, mutex = Barrier(8), Lock()
    datos = {}
    llamadas = []

    class Cache:
        def get(self, k):
            with mutex:
                return datos.get(k)
        def set(self, k, v, ex):
            with mutex:
                datos[k] = v

    class Lectura:
        def consultar(self, *args):
            with mutex:
                llamadas.append(1)
            sleep(.06)
            return [{'id': 'sintetico'}]

    cache = ConsultaConCache(Lectura(), Cache(), 'rafaga')
    def leer(_):
        barrera.wait(timeout=3)
        return cache.consultar(DETECTADO, {})
    with ThreadPoolExecutor(8) as workers:
        assert list(workers.map(leer, range(8))) == [[{'id': 'sintetico'}]] * 8
    assert len(llamadas) == 1


def test_planificador_externo_lee_estado_y_reanuda_tras_vencimiento(sistema_pg):
    tiempo = [datetime(2026, 12, 4, tzinfo=timezone.utc)]
    llamadas = []
    def adquirir():
        llamadas.append(tiempo[0])
        return {'publicados': 0}
    def planificador(ejecuta):
        proceso = Vigilancia(sistema_pg, habilitada=True, reloj=lambda: tiempo[0], ejecutar=ejecuta)
        proceso.fuentes['serfor'] = (timedelta(minutes=15), adquirir)
        return proceso
    api = planificador(False)
    assert not api.hilos
    planificador(True).consultar_si_corresponde('serfor')
    assert api.estado()['fuentes']['serfor']['estado'] == 'disponible'
    reiniciado = planificador(True)
    reiniciado.consultar_si_corresponde('serfor')
    assert len(llamadas) == 1
    tiempo[0] += timedelta(minutes=15)
    reiniciado.consultar_si_corresponde('serfor')
    assert len(llamadas) == 2
