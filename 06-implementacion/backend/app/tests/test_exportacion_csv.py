"""Contrato de la exportación para hojas de cálculo en español."""

import csv
import io
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.adaptadores.api import actual, crear_app, sistema
from app.adaptadores.exportacion_csv import generar_csv, limpiar_focos


def foco(identificador, fuente, lat, lon, fecha, frp=None, confianza=None, brillo=None):
    return {'id': identificador, 'fuente': fuente, 'producto': 'VIIRS_NOAA20_NRT',
            'latitud': lat, 'longitud': lon, 'fecha': fecha,
            'frp': frp, 'confianza': confianza, 'brillo': brillo}


def test_coordenadas_fecha_local_y_nulos_del_ejemplo():
    datos = [
        foco('nasa', 'NASA_FIRMS', -5.0605, -78.94832,
             '2026-12-07T19:38:00+00:00', 4.19, 'n', 337.36),
        foco('serfor', 'SERFOR', -15.181379999999933, -73.78659999999996,
             '2026-12-07T05:00:00+00:00'),
    ]
    filas = limpiar_focos(datos)
    assert [fila['id'] for fila in filas] == ['nasa', 'serfor']
    assert (filas[0]['latitud'], filas[0]['longitud'], filas[0]['fecha_local'],
            filas[0]['hora_local'], filas[0]['confianza']) == (
            '-5.06050', '-78.94832', '2026-12-07', '14:38:00', 'Nominal')
    assert (filas[1]['latitud'], filas[1]['longitud'], filas[1]['hora_local'],
            filas[1]['confianza'], filas[1]['brillo'], filas[1]['frp']) == (
            '-15.18138', '-73.78660', 'No especificada', 'Sin dato (SERFOR)', 'N/A', 'N/A')


def test_deduplica_entre_fuentes_y_ordena_fecha_y_frp():
    datos = [
        foco('serfor', 'SERFOR', -15.18138, -73.78660, '2026-12-07T05:00:00Z'),
        foco('nasa-baja', 'NASA_FIRMS', -5, -78, '2026-12-07T21:00:00Z', 2),
        foco('nasa-coincidente', 'NASA_FIRMS', -15.18136, -73.78662,
             '2026-12-07T19:38:00Z', 10, 'h'),
        foco('nasa-nueva', 'NASA_FIRMS', -6, -79, '2026-12-08T05:10:00Z', 1),
        foco('nasa-coincidente', 'NASA_FIRMS', -15.18136, -73.78662,
             '2026-12-07T19:38:00Z', 10, 'h'),
    ]
    assert [fila['id'] for fila in limpiar_focos(datos)] == [
        'nasa-nueva', 'nasa-coincidente', 'nasa-baja',
    ]


def test_csv_excel_abre_columnas_y_no_ejecuta_formulas():
    texto = generar_csv([foco('=1+1', 'SERFOR', -15.18, -73.78,
                             '2026-12-07T05:00:00+00:00')])
    assert texto.startswith('\ufeffsep=;\r\n')
    filas = list(csv.DictReader(io.StringIO(texto.split('\n', 1)[1]), delimiter=';'))
    assert len(filas) == 1
    assert filas[0]['id'] == "'=1+1"
    assert filas[0]['hora_local'] == 'No especificada'
    assert filas[0]['frp'] == 'N/A'


def test_acepta_csv_crudo_utf8_como_entrada():
    crudo = ('\ufeffid,latitud,longitud,fecha,fuente,producto,confianza,brillo,frp\n'
             'serfor,-15.181379999999933,-73.78659999999996,2026-12-07T05:00:00+00:00,'
             'SERFOR,FOCOS_CALOR_SERFOR,,,\n')
    fila = limpiar_focos(crudo.encode('utf-8'))[0]
    assert fila['latitud'] == '-15.18138'
    assert fila['hora_local'] == 'No especificada'


def test_endpoint_descarga_csv_limpio_sin_cambiar_la_consulta():
    datos = [foco('foco-1', 'SERFOR', -15.181379999999933, -73.78659999999996,
                  '2026-12-07T05:00:00+00:00')]
    filtros = []
    consulta = SimpleNamespace(ejecutar=lambda f, limite, offset: filtros.append((f, limite, offset)) or datos)
    app = crear_app()
    app.dependency_overrides[actual] = lambda: {'usuario': 'prueba'}
    app.dependency_overrides[sistema] = lambda: SimpleNamespace(consulta=consulta)
    respuesta = TestClient(app).get('/api/puntos-calor/exportar?fuente=SERFOR')
    assert respuesta.status_code == 200
    assert respuesta.headers['content-disposition'].endswith('focos-calor-peru.csv')
    assert respuesta.content.startswith(b'\xef\xbb\xbfsep=;\r\n')
    fila = next(csv.DictReader(io.StringIO(respuesta.text.split('\n', 1)[1]), delimiter=';'))
    assert fila['latitud'] == '-15.18138'
    assert fila['hora_local'] == 'No especificada'
    assert filtros[0][0]['fuente'] == 'SERFOR'
    assert filtros[0][1:] == (10001, 0)
    assert datos[0]['latitud'] == -15.181379999999933
