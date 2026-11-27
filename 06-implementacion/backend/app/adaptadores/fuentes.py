import csv
import io
from pathlib import Path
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
    def __init__(self, clave): self.clave = clave
    def obtener(self, dias):
        if not self.clave: raise RuntimeError('NASA_FIRMS_MAP_KEY no configurada')
        if not 1 <= dias <= 5: raise ValueError('Intervalo no permitido')
        url = f'https://firms.modaps.eosdis.nasa.gov/api/country/csv/{quote(self.clave, safe="")}/{self.producto}/PER/{dias}'
        try:
            with urlopen(url, timeout=25) as r:
                raw = r.read(10_000_001)
            if len(raw) > 10_000_000: raise ValueError('Respuesta demasiado grande')
            reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
            if not {'latitude','longitude','acq_date','acq_time'}.issubset(reader.fieldnames or []): raise ValueError('CSV no reconocido')
            return list(reader)
        except Exception:
            # No incluir URL (contiene la clave) ni la respuesta externa en el error.
            raise RuntimeError('No se pudo obtener un CSV válido de NASA FIRMS') from None
