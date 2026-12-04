import csv
import io
import json
import math
import time
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
from urllib.parse import quote

from shapely.geometry import Point, shape
from shapely.prepared import prep


@lru_cache(maxsize=1)
def _limite_peru():
    ruta = Path(__file__).resolve().parents[1] / 'fixtures' / 'limite_peru.geojson'
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    geometria = datos['geometry'] if datos['type'] == 'Feature' else datos
    return prep(shape(geometria))


def _dentro_del_peru(fila, limite):
    try:
        lat, lon = float(fila['latitude']), float(fila['longitude'])
    except (TypeError, ValueError):
        return False
    return math.isfinite(lat) and math.isfinite(lon) and limite.covers(Point(lon, lat))


class FixtureSatelitalAdapter:
    fuente = 'FIXTURE_DEMO'
    producto = 'VIIRS_DEMO'
    def obtener(self, dias):
        with (Path(__file__).resolve().parents[1] / 'fixtures' / 'observaciones.csv').open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))

class NASAFirmsAdapter:
    fuente = 'NASA_FIRMS'
    producto = 'VIIRS_NOAA20_NRT'
    extension = '-82,-19,-68,1'
    intentos_maximos = 3
    max_bytes = 10_000_000

    def __init__(self, clave):
        self.clave = (clave or '').strip()

    def obtener(self, dias):
        if not self.clave:
            raise RuntimeError('NASA_FIRMS_MAP_KEY no configurada')
        if not 1 <= dias <= 5:
            raise ValueError('Intervalo no permitido')
        limite = _limite_peru()
        url = (f'https://firms.modaps.eosdis.nasa.gov/api/area/csv/{quote(self.clave, safe="")}/'
               f'{self.producto}/{self.extension}/{dias}')
        for intento in range(self.intentos_maximos):
            try:
                with urlopen(url, timeout=25) as respuesta:
                    raw = respuesta.read(self.max_bytes + 1)
                if len(raw) > self.max_bytes:
                    raise ValueError('Respuesta demasiado grande')
                reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
                requeridos = {'latitude', 'longitude', 'acq_date', 'acq_time'}
                if not requeridos.issubset(reader.fieldnames or []):
                    raise ValueError('CSV no reconocido')
                return [fila for fila in reader if _dentro_del_peru(fila, limite)]
            except HTTPError as exc:
                transitorio = exc.code == 429 or 500 <= exc.code < 600
                if transitorio and intento < self.intentos_maximos - 1:
                    time.sleep(0.25 * (intento + 1))
                    continue
                raise RuntimeError('No se pudo obtener un CSV válido de NASA FIRMS') from None
            except (URLError, TimeoutError, OSError):
                if intento < self.intentos_maximos - 1:
                    time.sleep(0.25 * (intento + 1))
                    continue
                raise RuntimeError('No se pudo obtener un CSV válido de NASA FIRMS') from None
            except Exception:
                # No incluir URL (contiene la clave) ni la respuesta externa en el error.
                raise RuntimeError('No se pudo obtener un CSV válido de NASA FIRMS') from None
