"""Índice meteorológico de incendios publicado por el IDESEP de SENAMHI."""

import json
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely.errors import ShapelyError
from shapely.geometry import mapping, shape


HORA_PERU = timezone(timedelta(hours=-5))

NIVELES = {
    'ALTO': ('alto', 'alto'),
    'MUY ALTO': ('muy_alto', 'muy alto'),
    'EXTREMO': ('extremo', 'extremo'),
}
NIVELES_RECONOCIDOS = NIVELES.keys() | {'BAJO', 'MODERADO'}


class BoletinNoVigente(ValueError):
    """La fuente respondió, pero el producto aún no corresponde al día de Perú."""


class SenamhiAdapter:
    fuente = 'SENAMHI'
    url = (
        'https://idesep.senamhi.gob.pe/geoserver/g_09_03/'
        '09_03_999_03_001_513_0000_00_00/ows'
    )
    capa = 'g_09_03:09_03_999_03_001_513_0000_00_00'
    limite_por_nivel = 12
    max_bytes = 16_000_000

    def __init__(self, reloj=None):
        self.reloj = reloj or (lambda: datetime.now(HORA_PERU))

    def obtener(self):
        metadatos = self._leer(propertyName='rango,intensidad,fecha')
        niveles = {self._nivel(feature): feature['properties'] for feature in metadatos}
        if len(niveles) != len(metadatos):
            raise ValueError('SENAMHI publicó niveles duplicados')
        fechas = {datos.get('fecha') for datos in niveles.values()}
        if len(fechas) != 1 or not isinstance(fecha_texto := fechas.pop(), str):
            raise ValueError('SENAMHI publicó una fecha de producto inconsistente')
        fecha = date.fromisoformat(fecha_texto)
        inicio = datetime.combine(fecha, time.min, HORA_PERU)
        fin = inicio + timedelta(days=1)
        self._validar_vigencia(inicio, fin)

        elevados = {nivel: datos for nivel, datos in niveles.items() if nivel in NIVELES}
        zonas = []
        if elevados:
            geometria = self._leer(CQL_FILTER="intensidad IN ('ALTO','MUY ALTO','EXTREMO')")
            propiedades = {self._nivel(feature): feature['properties'] for feature in geometria}
            if propiedades != elevados or len(geometria) != len(elevados):
                raise ValueError('SENAMHI actualizó la capa durante la consulta')
            for feature in geometria:
                zonas.extend(self._zonas(feature, fecha))

        self._validar_vigencia(inicio, fin)
        zonas.sort(key=lambda zona: ('extremo', 'muy_alto', 'alto').index(zona['nivel']))
        return {
            'fuente': self.fuente,
            'fecha': inicio.isoformat(),
            'valido_hasta': fin.isoformat(),
            'limite_por_nivel': self.limite_por_nivel,
            'zonas': zonas,
        }

    def _validar_vigencia(self, inicio, fin):
        if not inicio <= self.reloj() < fin:
            raise BoletinNoVigente('El producto de SENAMHI está fuera de su fecha en Perú')

    def _leer(self, **filtro):
        consulta = urlencode({
            'service': 'WFS',
            'version': '2.0.0',
            'request': 'GetFeature',
            'typeNames': self.capa,
            'outputFormat': 'application/json',
            'srsName': 'EPSG:4326',
            **filtro,
        })
        with urlopen(f'{self.url}?{consulta}', timeout=25) as respuesta:
            contenido = respuesta.read(self.max_bytes + 1)
        if len(contenido) > self.max_bytes:
            raise ValueError('La respuesta de SENAMHI excede el tamaño permitido')
        datos = json.loads(contenido)
        if not isinstance(datos, dict) or datos.get('type') != 'FeatureCollection':
            raise ValueError('La respuesta de SENAMHI no es una colección GeoJSON')
        features = datos.get('features')
        if not isinstance(features, list) or not 1 <= len(features) <= len(NIVELES_RECONOCIDOS):
            raise ValueError('SENAMHI no publicó una colección utilizable')
        return features

    @staticmethod
    def _nivel(feature):
        if not isinstance(feature, dict) or feature.get('type') != 'Feature':
            raise ValueError('SENAMHI publicó un elemento GeoJSON inesperado')
        datos = feature.get('properties')
        if not isinstance(datos, dict):
            raise ValueError('SENAMHI omitió las propiedades del área')
        intensidad = datos.get('intensidad')
        rango = datos.get('rango')
        if (not isinstance(intensidad, str) or intensidad not in NIVELES_RECONOCIDOS
                or not isinstance(rango, str) or not rango.strip()):
            raise ValueError('SENAMHI publicó un nivel o rango no reconocido')
        return intensidad

    def _zonas(self, feature, fecha):
        datos = feature['properties']
        nivel, etiqueta = NIVELES[datos['intensidad']]
        geometria = feature.get('geometry')
        if not isinstance(geometria, dict) or geometria.get('type') not in ('Polygon', 'MultiPolygon'):
            raise ValueError('SENAMHI publicó una geometría incompatible')
        try:
            area = shape(geometria)
            partes = area.geoms if area.geom_type == 'MultiPolygon' else (area,)
            poligonos = sorted((parte for parte in partes if parte.area > 0),
                               key=lambda parte: parte.area, reverse=True)
            zonas = []
            for indice, poligono in enumerate(poligonos[:self.limite_por_nivel], start=1):
                zonas.append(self._zona(poligono, nivel, etiqueta, datos['rango'], fecha, indice))
        except (IndexError, TypeError, ShapelyError) as exc:
            raise ValueError('SENAMHI publicó polígonos ilegibles') from exc
        if not zonas:
            raise ValueError('SENAMHI publicó un nivel elevado sin polígonos')
        return zonas

    @staticmethod
    def _zona(poligono, nivel, etiqueta, rango, fecha, indice):
        if not poligono.is_valid:
            poligono = poligono.buffer(0)
        if poligono.is_empty:
            raise ValueError('SENAMHI publicó un polígono sin área')
        oeste, sur, este, norte = poligono.bounds
        if not (-82 <= oeste <= este <= -68 and -19 <= sur <= norte <= 1):
            raise ValueError('SENAMHI publicó coordenadas fuera del ámbito peruano')

        simplificado = poligono.simplify(0.01, preserve_topology=True)
        punto = poligono.representative_point()
        if not simplificado.contains(punto):
            simplificado = poligono
        return {
            'id': f'senamhi-{fecha.isoformat()}-{nivel}-{indice}',
            'nombre': f'Área de peligro {etiqueta}',
            'latitud': punto.y,
            'longitud': punto.x,
            'nivel': nivel,
            'valor': None,
            'rango': rango,
            'geometria': mapping(simplificado),
        }
