import subprocess
import sys

import pytest

from app import worker


def test_openapi_sin_iniciar_conexiones():
    from app.main import app

    paths = app.openapi()['paths']
    assert '/api/health' in paths
    assert '/api/vigilancia' in paths
    assert '/api/ingesta' in paths
    assert '/api/puntos-calor/exportar' in paths
    assert '/api/admin/usuarios' in paths


def test_worker_dispatcha_el_consumer_seleccionado(monkeypatch):
    llamadas = []
    handler = object()
    class Broker:
        def consumir(self, nombre, seleccionado):
            llamadas.append((nombre, seleccionado))
    cierres = []
    class Repo:
        def cerrar(self):
            cierres.append(True)
    from app.infraestructura.composicion import Sistema
    sistema = Sistema(Repo(), Broker(), None, {'alertas': handler}, None, 'rabbitmq')
    monkeypatch.setattr(worker, 'construir', lambda modo: sistema)
    worker.main(['alertas'])
    assert cierres == [True]
    assert llamadas == [('alertas', handler)]


def test_worker_rechaza_roles_desconocidos():
    with pytest.raises(SystemExit) as error:
        worker.main(['otro'])
    assert error.value.code == 2


def test_worker_cli_ejecutable_valida_argumentos_sin_conectar():
    result = subprocess.run(
        [sys.executable, '-m', 'app.worker', 'otro'],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 2
    assert 'invalid choice' in result.stderr
