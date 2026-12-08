import io
import json
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from shapely.geometry import Point, shape

from app.adaptadores import senamhi
from app.adaptadores.senamhi import BoletinNoVigente, HORA_PERU, SenamhiAdapter


FECHA = '2026-12-03'
MEDIODIA = datetime(2026, 12, 3, 12, tzinfo=HORA_PERU)
POLIGONO = [
    [(-74, -14), (-73, -14), (-73, -13), (-74, -13), (-74, -14)],
    [(-73.8, -13.8), (-73.8, -13.2), (-73.2, -13.2), (-73.2, -13.8), (-73.8, -13.8)],
]


def area(intensidad='ALTO', rango='80 - 90', fecha=FECHA, geometria=None):
    return {
        'type': 'Feature',
        'properties': {'intensidad': intensidad, 'rango': rango, 'fecha': fecha},
        'geometry': geometria,
    }


def responder(monkeypatch, *lotes):
    llamadas = []
    respuestas = iter(lotes)

    def abrir(url, timeout):
        llamadas.append(parse_qs(urlparse(url).query))
        datos = {'type': 'FeatureCollection', 'features': next(respuestas)}
        return io.BytesIO(json.dumps(datos).encode())

    monkeypatch.setattr(senamhi, 'urlopen', abrir)
    return llamadas


def test_senamhi_usa_poligono_y_clase_publicados(monkeypatch):
    geometria = {'type': 'MultiPolygon', 'coordinates': [POLIGONO]}
    llamadas = responder(monkeypatch, [area()], [area(geometria=geometria)])
    reporte = SenamhiAdapter(reloj=lambda: MEDIODIA).obtener()
    assert reporte['fecha'] == '2026-12-03T00:00:00-05:00'
    assert reporte['valido_hasta'] == '2026-12-04T00:00:00-05:00'
    assert reporte['fuente'] == 'SENAMHI'
    assert llamadas[0]['propertyName'] == ['rango,intensidad,fecha']
    assert llamadas[1]['CQL_FILTER'] == ["intensidad IN ('ALTO','MUY ALTO','EXTREMO')"]
    zona, = reporte['zonas']
    assert zona['nivel'] == 'alto'
    assert zona['rango'] == '80 - 90'
    assert zona['valor'] is None
    punto = Point(zona['longitud'], zona['latitud'])
    assert shape(geometria).contains(punto)
    assert shape(zona['geometria']).contains(punto)


def test_senamhi_informa_dia_sin_areas_elevadas(monkeypatch):
    llamadas = responder(monkeypatch, [area('BAJO', '0 - 60')])
    reporte = SenamhiAdapter(reloj=lambda: MEDIODIA).obtener()
    assert reporte['zonas'] == []
    assert len(llamadas) == 1


@pytest.mark.parametrize('reloj', [MEDIODIA - timedelta(days=1), MEDIODIA + timedelta(hours=12)])
def test_senamhi_rechaza_producto_fuera_del_dia_local(monkeypatch, reloj):
    llamadas = responder(monkeypatch, [area()])
    with pytest.raises(BoletinNoVigente, match='fuera de su fecha'):
        SenamhiAdapter(reloj=lambda: reloj).obtener()
    assert len(llamadas) == 1


def test_senamhi_rechaza_actualizacion_concurrente_del_producto(monkeypatch):
    responder(monkeypatch, [area()], [area(fecha='2026-12-04')])
    with pytest.raises(ValueError, match='actualizó la capa'):
        SenamhiAdapter(reloj=lambda: MEDIODIA).obtener()
