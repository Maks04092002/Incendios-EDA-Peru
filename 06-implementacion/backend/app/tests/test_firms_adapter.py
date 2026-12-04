import io
from urllib.error import HTTPError, URLError

import pytest

from app.adaptadores import fuentes
from app.adaptadores.fuentes import NASAFirmsAdapter


CSV_VALIDO = b'latitude,longitude,acq_date,acq_time,confidence,frp\n-13.1,-74.2,2026-11-27,0315,h,4.2\n'


class Respuesta:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, limite):
        assert limite == 10_000_001
        return self.payload


def test_firms_exige_clave_y_rango_de_dias():
    with pytest.raises(RuntimeError, match='MAP_KEY no configurada'):
        NASAFirmsAdapter(None).obtener(1)
    with pytest.raises(ValueError, match='Intervalo no permitido'):
        NASAFirmsAdapter('clave-de-prueba').obtener(6)


def test_firms_parsea_csv_y_limita_consulta_al_peru(monkeypatch):
    llamadas = []
    def fake(url, timeout):
        llamadas.append((url, timeout))
        return Respuesta(CSV_VALIDO)
    monkeypatch.setattr(fuentes, 'urlopen', fake)
    filas = NASAFirmsAdapter('clave/de/prueba').obtener(2)
    assert filas[0]['latitude'] == '-13.1'
    assert '/api/area/csv/' in llamadas[0][0]
    assert 'VIIRS_NOAA20_NRT/-82,-19,-68,1/2' in llamadas[0][0]
    assert llamadas[0][1] == 25
    assert 'clave%2Fde%2Fprueba' in llamadas[0][0]

def test_firms_descarta_focos_de_vecinos_y_mar_en_la_misma_extension(monkeypatch):
    csv = CSV_VALIDO + (
        b'-2.90,-79.00,2026-11-27,0315,h,1\n'
        b'-16.50,-68.15,2026-11-27,0315,h,1\n'
        b'-11.00,-81.00,2026-11-27,0315,h,1\n'
        b'nan,-74.20,2026-11-27,0315,h,1\n'
    )
    monkeypatch.setattr(fuentes, 'urlopen', lambda *_args, **_kwargs: Respuesta(csv))
    filas = NASAFirmsAdapter('clave').obtener(1)
    assert [(fila['latitude'], fila['longitude']) for fila in filas] == [('-13.1', '-74.2')]


def test_firms_reintenta_errores_transitorios(monkeypatch):
    llamadas = 0
    esperas = []
    def fake(url, timeout):
        nonlocal llamadas
        llamadas += 1
        if llamadas < 3:
            raise URLError('conexión temporal')
        return Respuesta(CSV_VALIDO)
    monkeypatch.setattr(fuentes, 'urlopen', fake)
    monkeypatch.setattr(fuentes.time, 'sleep', esperas.append)
    assert len(NASAFirmsAdapter('clave').obtener(1)) == 1
    assert llamadas == 3
    assert esperas == [0.25, 0.5]


def test_firms_no_reintenta_http_403(monkeypatch):
    calls = []
    def forbidden(url, timeout):
        calls.append(url)
        raise HTTPError(url, 403, 'forbidden', None, io.BytesIO(b''))
    monkeypatch.setattr(fuentes, 'urlopen', forbidden)
    with pytest.raises(RuntimeError, match='CSV válido') as error:
        NASAFirmsAdapter('secreto-no-visible').obtener(1)
    assert len(calls) == 1
    assert 'secreto-no-visible' not in str(error.value)


@pytest.mark.parametrize('codigo', [429, 500, 503])
def test_firms_reintenta_http_temporal(monkeypatch, codigo):
    llamadas = []
    esperas = []
    def temporal(url, timeout):
        llamadas.append(codigo)
        if len(llamadas) < 3:
            raise HTTPError(url, codigo, 'temporal', None, io.BytesIO(b''))
        return Respuesta(CSV_VALIDO)
    monkeypatch.setattr(fuentes, 'urlopen', temporal)
    monkeypatch.setattr(fuentes.time, 'sleep', esperas.append)
    assert len(NASAFirmsAdapter('clave-de-prueba').obtener(1)) == 1
    assert len(llamadas) == 3
    assert esperas == [0.25, 0.5]


def test_firms_agota_reintentos_por_timeout_sin_exponer_clave(monkeypatch):
    llamadas = []
    def timeout(url, timeout):
        llamadas.append(timeout)
        raise TimeoutError('fallo simulado')
    monkeypatch.setattr(fuentes, 'urlopen', timeout)
    monkeypatch.setattr(fuentes.time, 'sleep', lambda _: None)
    with pytest.raises(RuntimeError) as error:
        NASAFirmsAdapter('clave-de-prueba').obtener(1)
    assert len(llamadas) == 3
    assert 'clave-de-prueba' not in str(error.value)


def test_firms_rechaza_csv_con_campos_inesperados(monkeypatch):
    monkeypatch.setattr(fuentes, 'urlopen', lambda *_args, **_kwargs: Respuesta(b'lat,lon\n1,2\n'))
    with pytest.raises(RuntimeError, match='CSV válido'):
        NASAFirmsAdapter('clave').obtener(1)


def test_firms_rechaza_respuesta_mayor_al_limite(monkeypatch):
    monkeypatch.setattr(fuentes, 'urlopen', lambda *_args, **_kwargs: Respuesta(b'x' * 10_000_001))
    with pytest.raises(RuntimeError, match='CSV válido'):
        NASAFirmsAdapter('clave').obtener(1)
