"""Focos de calor publicados en el visor nacional de SERFOR."""
from datetime import datetime, timedelta, timezone
import json
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import certifi

from app.aplicacion.puertos import FilaRechazada


HORA_PERU = timezone(timedelta(hours=-5))


class SerforAdapter:
    fuente = 'SERFOR'
    producto = 'FOCOS_CALOR_SERFOR'
    url = ('https://geo.serfor.gob.pe/geoservicios/rest/services/'
           'Visor/Incendios_Forestales/MapServer/0/query')
    limite_pagina = 500
    max_paginas = 10
    max_bytes = 2_000_000
    intentos_maximos = 3

    def __init__(self, reloj=None):
        self.reloj = reloj or (lambda: datetime.now(HORA_PERU))
        self.contexto_tls = ssl.create_default_context(cafile=certifi.where())

    def obtener(self, dias):
        if not 1 <= dias <= 5:
            raise ValueError('Intervalo no permitido')
        hoy = self.reloj().astimezone(HORA_PERU).date()
        desde = hoy - timedelta(days=dias - 1)
        filas = []
        for _ in range(self.max_paginas):
            contenido = self._leer_pagina(len(filas))
            elementos = contenido['features']
            for item in elementos:
                try:
                    filas.append(self._fila(item))
                except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
                    filas.append(FilaRechazada(str(exc)))
            if not contenido.get('exceededTransferLimit'):
                break
            if not elementos:
                raise ValueError('SERFOR publicó una página incompleta')
        else:
            raise ValueError('SERFOR excedió el límite de páginas')
        inicio, fin = desde.isoformat(), hoy.isoformat()
        recientes = [
            fila for fila in filas
            if isinstance(fila, FilaRechazada) or inicio <= fila['acq_date'] <= fin
        ]
        if filas and not recientes:
            raise ValueError('SERFOR no publicó registros dentro del periodo reciente')
        return recientes

    def _leer_pagina(self, desplazamiento):
        params = urlencode({
            'where': '1=1',
            'outFields': 'OBJECTID,NOMDEP,NOMPRO,NOMDIS,FECHA,HORA,SENSAT',
            'outSR': 4326,
            'orderByFields': 'OBJECTID',
            'resultOffset': desplazamiento,
            'resultRecordCount': self.limite_pagina,
            'f': 'geojson',
        })
        for intento in range(self.intentos_maximos):
            try:
                with urlopen(f'{self.url}?{params}', timeout=20, context=self.contexto_tls) as respuesta:
                    raw = respuesta.read(self.max_bytes + 1)
                break
            except HTTPError as exc:
                if (exc.code != 429 and not 500 <= exc.code < 600) or intento == self.intentos_maximos - 1:
                    raise
            except (URLError, TimeoutError, OSError):
                if intento == self.intentos_maximos - 1:
                    raise
            time.sleep(0.25 * (intento + 1))
        if len(raw) > self.max_bytes:
            raise ValueError('SERFOR excedió el tamaño de respuesta permitido')
        datos = json.loads(raw)
        if (not isinstance(datos, dict) or datos.get('type') != 'FeatureCollection'
                or not isinstance(datos.get('features'), list)
                or len(datos['features']) > self.limite_pagina):
            raise ValueError('La capa SERFOR no respondió con una página GeoJSON válida')
        return datos

    @staticmethod
    def _fila(item):
        if not isinstance(item, dict) or item.get('type') != 'Feature':
            raise ValueError('Registro SERFOR inválido')
        atributos = item['properties']
        geometria = item['geometry']
        if not isinstance(geometria, dict) or geometria.get('type') != 'Point':
            raise ValueError('SERFOR publicó un foco sin coordenadas')
        lon, lat = geometria['coordinates']
        if not (-82 <= lon <= -68 and -19 <= lat <= 1):
            raise ValueError('SERFOR publicó un foco fuera del ámbito peruano')
        if not isinstance(atributos, dict) or not atributos.get('NOMDEP') or not atributos.get('NOMPRO'):
            raise ValueError('SERFOR publicó un foco sin jurisdicción peruana')
        fecha = datetime.fromtimestamp(atributos['FECHA'] / 1000, HORA_PERU).date()
        return {
            'longitude': lon, 'latitude': lat,
            # FECHA indica el día peruano. HORA se conserva tal como la publica la capa.
            'acq_date': fecha.isoformat(), 'acq_time': '0500', 'fecha_precision': 'dia',
            'hora_fuente': atributos.get('HORA'), 'satellite': atributos.get('SENSAT'),
            'departamento': atributos['NOMDEP'], 'provincia': atributos['NOMPRO'],
            'distrito': atributos.get('NOMDIS'), 'id_fuente': atributos['OBJECTID'],
        }
