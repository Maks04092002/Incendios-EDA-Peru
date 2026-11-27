import csv
import io
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
from urllib.parse import quote

class FixtureSatelitalAdapter:
    fuente = 'FIXTURE_DEMO'
    producto = 'VIIRS_DEMO'
    def obtener(self, dias):
        with (Path(__file__).resolve().parents[1] / 'fixtures' / 'observaciones.csv').open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))

class NASAFirmsAdapter:
    fuente = 'NASA_FIRMS'
    producto = 'VIIRS_NOAA20_NRT'
    intentos_maximos = 3
    max_bytes = 10_000_000

    def __init__(self, clave): self.clave = clave

    def obtener(self, dias):
        if not self.clave:
            raise RuntimeError('NASA_FIRMS_MAP_KEY no configurada')
        if not 1 <= dias <= 5:
            raise ValueError('Intervalo no permitido')
        url = f'https://firms.modaps.eosdis.nasa.gov/api/country/csv/{quote(self.clave, safe="")}/{self.producto}/PER/{dias}'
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
                return list(reader)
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
