from dataclasses import asdict
from datetime import datetime, timezone
import io
import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

import pytest

from app.adaptadores import serfor
from app.adaptadores.serfor import SerforAdapter
from app.aplicacion.casos_uso import (
    EvaluadorRiesgoService,
    GestionarAlertasUseCase,
    IngestaSatelitalUseCase,
)
from app.dominio.modelos import ALERTA, DETECTADO, EVALUADO, Evento


AHORA = datetime(2026, 12, 3, 15, tzinfo=timezone.utc)
DOS_DE_DICIEMBRE = 1796187600000


def foco(codigo, fecha=DOS_DE_DICIEMBRE, longitud=-74.22, latitud=-13.16):
    return {
        'type': 'Feature',
        'geometry': {'type': 'Point', 'coordinates': [longitud, latitud]},
        'properties': {
            'OBJECTID': codigo, 'FECHA': fecha, 'HORA': '13:30', 'SENSAT': 'VIIRS',
            'NOMDEP': 'AYACUCHO', 'NOMPRO': 'HUAMANGA', 'NOMDIS': 'AYACUCHO',
        },
    }


def responder(monkeypatch, *paginas):
    llamadas = []
    pendientes = iter(paginas)

    def abrir(url, timeout, context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        llamadas.append(parse_qs(urlparse(url).query))
        focos, hay_mas = next(pendientes)
        contenido = {'type': 'FeatureCollection', 'features': focos}
        if hay_mas:
            contenido['exceededTransferLimit'] = True
        return io.BytesIO(json.dumps(contenido).encode())

    monkeypatch.setattr(serfor, 'urlopen', abrir)
    return llamadas


class Publicador:
    def __init__(self):
        self.eventos = []

    def publicar(self, evento):
        self.eventos.append(Evento.desde_dict(asdict(evento)))


def test_serfor_publica_aviso_termico_con_fecha_y_referencia_originales(monkeypatch):
    responder(monkeypatch, ([foco(101)], False), ([foco(101)], False))
    fuente = SerforAdapter(reloj=lambda: AHORA)
    publicador = Publicador()
    ingesta = IngestaSatelitalUseCase(fuente, publicador)
    assert ingesta.ejecutar(2)['publicados'] == 1
    assert ingesta.ejecutar(2)['publicados'] == 1
    deteccion, repetida = publicador.eventos
    assert deteccion.tipo == DETECTADO
    assert deteccion.id == repetida.id
    assert deteccion.datos['fecha'] == '2026-12-02T05:00:00+00:00'
    assert deteccion.datos['confianza'] is None
    original = deteccion.datos['original']
    assert original['fecha_precision'] == 'dia'
    assert original['hora_fuente'] == '13:30'
    assert original['id_fuente'] == 101
    assert original['departamento'] == 'AYACUCHO'
    assert original['provincia'] == 'HUAMANGA'
    assert original['distrito'] == 'AYACUCHO'

    evaluador = EvaluadorRiesgoService(None, publicador, None)
    evaluador.ejecutar(deteccion)
    evaluacion, alerta = publicador.eventos[-2:]
    assert evaluacion.tipo == EVALUADO
    assert evaluacion.datos['estado'] == 'NO_EVALUADO'
    assert evaluacion.datos['nivel'] is None
    assert evaluacion.datos['solicitar_alerta'] is True
    assert evaluacion.datos['version_regla'] == 'serfor-revision-1'

    assert alerta.tipo == ALERTA
    assert alerta.correlacion_id == deteccion.datos['id']
    assert alerta.datos['evaluacion_id'] == evaluacion.datos['id']
    assert alerta.datos['fuente'] == 'SERFOR'
    assert (alerta.datos['canal'], alerta.datos['estado'], alerta.datos['nivel']) == (
        'PANEL', 'PUBLICADA', 'REVISAR'
    )
    GestionarAlertasUseCase(None).ejecutar(alerta)
    evaluador.ejecutar(repetida)
    assert [evento.id for evento in publicador.eventos[-2:]] == [evaluacion.id, alerta.id]


def test_serfor_pagina_resultados_y_omite_focos_antiguos(monkeypatch):
    antiguo = foco(100, fecha=DOS_DE_DICIEMBRE - 86400000)
    llamadas = responder(monkeypatch, ([antiguo], True), ([foco(101)], False))
    fuente = SerforAdapter(reloj=lambda: AHORA)
    assert [fila['id_fuente'] for fila in fuente.obtener(2)] == [101]
    assert [llamada['resultOffset'] for llamada in llamadas] == [['0'], ['1']]
    assert llamadas[0]['orderByFields'] == ['OBJECTID']
    assert llamadas[0]['outSR'] == ['4326']


def test_serfor_informa_capa_desactualizada(monkeypatch):
    responder(monkeypatch, ([foco(101, fecha=DOS_DE_DICIEMBRE - 86400000)], False))
    with pytest.raises(ValueError, match='periodo reciente'):
        SerforAdapter(reloj=lambda: AHORA).obtener(2)


def test_serfor_rechaza_ubicacion_fuera_del_ambito_peruano(monkeypatch):
    responder(monkeypatch, ([foco(101, longitud=-67)], False))
    publicador = Publicador()
    fuente = SerforAdapter(reloj=lambda: AHORA)
    reporte = IngestaSatelitalUseCase(fuente, publicador).ejecutar(2)
    assert reporte['publicados'] == 0
    assert reporte['rechazados'] == 1
    assert 'fuera del ámbito peruano' in reporte['errores'][0]['motivo']
    assert not publicador.eventos


def test_serfor_rechaza_fila_incompleta_y_publica_el_resto_del_lote(monkeypatch):
    sin_provincia = foco(102)
    del sin_provincia['properties']['NOMPRO']
    llamadas = responder(monkeypatch, ([foco(101), sin_provincia], True), ([foco(103)], False))
    publicador = Publicador()
    fuente = SerforAdapter(reloj=lambda: AHORA)

    reporte = IngestaSatelitalUseCase(fuente, publicador).ejecutar(2)

    assert reporte['publicados'] == 2
    assert reporte['rechazados'] == 1
    assert reporte['errores'] == [
        {'fila': 2, 'motivo': 'SERFOR publicó un foco sin jurisdicción peruana'}
    ]
    assert [evento.datos['original']['id_fuente'] for evento in publicador.eventos] == [101, 103]
    assert [llamada['resultOffset'] for llamada in llamadas] == [['0'], ['2']]


def test_serfor_reintenta_error_tls_temporal_y_procesa_una_sola_vez(monkeypatch):
    llamadas = []
    contenido = json.dumps({'type': 'FeatureCollection', 'features': [foco(101)]}).encode()

    def abrir(url, timeout, context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        llamadas.append(url)
        if len(llamadas) == 1:
            raise URLError(ssl.SSLCertVerificationError('certificado no verificado'))
        return io.BytesIO(contenido)

    monkeypatch.setattr(serfor, 'urlopen', abrir)
    monkeypatch.setattr(serfor.time, 'sleep', lambda _: None)
    publicador = Publicador()
    reporte = IngestaSatelitalUseCase(SerforAdapter(reloj=lambda: AHORA), publicador).ejecutar(2)
    assert (reporte['publicados'], reporte['rechazados']) == (1, 0)
    assert len(llamadas) == 2 and len(publicador.eventos) == 1


def test_serfor_agota_reintentos_tls_sin_desactivar_verificacion(monkeypatch):
    llamadas = []

    def abrir(url, timeout, context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        llamadas.append(url)
        raise URLError(ssl.SSLCertVerificationError('certificado no verificado'))

    monkeypatch.setattr(serfor, 'urlopen', abrir)
    monkeypatch.setattr(serfor.time, 'sleep', lambda _: None)
    with pytest.raises(URLError) as error:
        SerforAdapter(reloj=lambda: AHORA).obtener(2)
    assert isinstance(error.value.reason, ssl.SSLCertVerificationError)
    assert len(llamadas) == 3


def test_serfor_no_reintenta_error_http_permanente(monkeypatch):
    llamadas = []

    def abrir(url, timeout, context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        llamadas.append(url)
        raise HTTPError(url, 403, 'Prohibido', {}, None)

    monkeypatch.setattr(serfor, 'urlopen', abrir)
    with pytest.raises(HTTPError):
        SerforAdapter(reloj=lambda: AHORA).obtener(2)
    assert len(llamadas) == 1
