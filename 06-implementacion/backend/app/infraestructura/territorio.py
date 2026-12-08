"""Importación explícita y lectura transaccional de instantáneas ANP."""
from datetime import date
from hashlib import sha256
import json
from urllib.parse import urlsplit

from psycopg.types.json import Jsonb

MAX_BYTES = 35_000_000
MAX_FILAS = 4000
CAMPOS = ('fuente', 'url', 'licencia', 'alcance', 'fecha_corte', 'fecha_descarga')


def leer_archivo(path, limite):
    with path.open('rb') as archivo:
        datos = archivo.read(limite + 1)
    if len(datos) > limite:
        raise ValueError('Archivo ANP supera el tamaño permitido')
    return datos


def texto(dato, longitud):
    if not isinstance(dato, str) or not dato.strip() or len(dato) > longitud or '\x00' in dato:
        raise ValueError('Campo de ANP inválido')
    return dato.strip()


def importar_anp(repo, geojson, metadatos):
    datos = leer_archivo(geojson, MAX_BYTES)
    meta = json.loads(leer_archivo(metadatos, 8_192))
    if not isinstance(meta, dict) or set(meta) != set(CAMPOS):
        raise ValueError('Metadatos de ANP incompletos')
    fuente, url, licencia, alcance = (texto(meta[c], 300) for c in CAMPOS[:4])
    enlace = urlsplit(url)
    if enlace.scheme != 'https' or not enlace.hostname or enlace.username or enlace.password:
        raise ValueError('El origen ANP requiere una URL HTTPS sin credenciales')
    corte = date.fromisoformat(meta['fecha_corte']) if meta['fecha_corte'] else None
    descarga = date.fromisoformat(meta['fecha_descarga'])
    if corte is not None and corte > descarga:
        raise ValueError('La fecha de corte no puede ser posterior a la descarga')
    huella = sha256(datos).hexdigest()
    version = sha256(json.dumps([huella, fuente, url, licencia, alcance, str(corte)],
                               ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    documento = json.loads(datos)
    if (not isinstance(documento, dict) or documento.get('type') != 'FeatureCollection'
            or documento.get('crs') is not None or documento.get('exceededTransferLimit')):
        raise ValueError('Se requiere GeoJSON completo, en orden longitud/latitud y CRS WGS84')
    filas = documento.get('features')
    if not isinstance(filas, list) or not 1 <= len(filas) <= MAX_FILAS:
        raise ValueError('Número de geometrías ANP inválido')
    areas = []
    for fila in filas:
        if not isinstance(fila, dict) or fila.get('type') != 'Feature':
            raise ValueError('Cada registro ANP debe ser una entidad GeoJSON')
        geom, propiedades = fila.get('geometry'), fila.get('properties')
        if (not isinstance(geom, dict) or geom.get('type') not in ('Polygon', 'MultiPolygon')
                or geom.get('crs') is not None or not isinstance(propiedades, dict)):
            raise ValueError('Geometría ANP incompatible')
        atributos = {k.lower(): v for k, v in propiedades.items()}
        areas.append((version, texto(atributos.get('anp_codi'), 40), texto(atributos.get('anp_nomb'), 180),
                      texto(atributos.get('anp_cate'), 100), Jsonb(geom)))

    with repo.conexion() as db:
        db.execute('SELECT pg_advisory_xact_lock(hashtext(%s)::bigint)', ('anp:' + repo.schema,))
        insertada = db.execute(
            '''INSERT INTO anp_version(version,sha256,fuente,url,licencia,alcance,fecha_corte,fecha_descarga)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING version''',
            (version, huella, fuente, url, licencia, alcance, corte, descarga),
        ).fetchone()
        if insertada:
            with db.cursor() as cursor:
                cursor.executemany(
                    '''INSERT INTO anp_geometria(version,codigo,nombre,categoria,geom)
                       VALUES (%s,%s,%s,%s,ST_Multi(ST_GeomFromGeoJSON(%s)))''', areas)
        db.execute('UPDATE anp_version SET activa=FALSE WHERE activa AND version<>%s', (version,))
        db.execute('UPDATE anp_version SET activa=TRUE WHERE version=%s AND NOT activa', (version,))
    return {'version': version, 'sha256': huella, 'geometrias': len(areas)}


class ContextoANPPostGIS:
    def __init__(self, db):
        self.db = db

    def metadatos(self):
        fila = self.db.execute(
            '''SELECT version, fuente, url, alcance, licencia, fecha_corte::text, fecha_descarga::text
               FROM anp_version WHERE activa'''
        ).fetchone()
        return dict(fila) if fila else None

    def consultar(self, latitud, longitud):
        fila = self.db.execute(
            '''WITH punto AS (SELECT ST_SetSRID(ST_MakePoint(%s,%s),4326) AS geom)
               SELECT v.version, v.fuente, v.url, v.alcance, v.licencia,
                      v.fecha_corte::text, v.fecha_descarga::text, coincidencias.areas
               FROM anp_version v
               CROSS JOIN LATERAL (
                 SELECT COALESCE(jsonb_agg(to_jsonb(a) ORDER BY a.codigo,a.nombre,a.categoria), '[]') AS areas
                 FROM (
                   SELECT g.codigo, g.nombre, g.categoria,
                          CASE WHEN bool_or(ST_Contains(g.geom,p.geom))
                               THEN 'INTERIOR' ELSE 'LIMITE' END AS posicion
                   FROM anp_geometria g CROSS JOIN punto p
                   WHERE g.version=v.version AND ST_Covers(g.geom,p.geom)
                   GROUP BY g.codigo,g.nombre,g.categoria
                 ) a
               ) coincidencias WHERE v.activa''', (longitud, latitud),
        ).fetchone()
        if not fila:
            return {'estado': 'SIN_DATOS', 'areas': []}
        return {**fila, 'estado': 'COINCIDE' if fila['areas'] else 'SIN_COINCIDENCIA'}
