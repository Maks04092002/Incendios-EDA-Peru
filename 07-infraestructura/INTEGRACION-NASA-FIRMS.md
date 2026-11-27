# Integración NASA FIRMS

## Alcance del adaptador

`NASAFirmsAdapter` solicita un CSV por país para Perú (`PER`), producto `VIIRS_NOAA20_NRT` y un intervalo de uno a cinco días. La clave se toma exclusivamente de `NASA_FIRMS_MAP_KEY`; no aparece en código, reportes ni excepciones.

| Control | Implementación |
| --- | --- |
| Clave requerida | Falla de forma controlada si no existe. |
| Límite geográfico | Segmento de país `PER` en la ruta FIRMS. |
| Ventana | 1 a 5 días, validada antes de la petición. |
| Timeout | 25 segundos. |
| Tamaño máximo | 10 MB de CSV. |
| Reintentos | Hasta 3 ante red, timeout, HTTP 429 o 5xx. |
| Errores no transitorios | HTTP 4xx se rechaza sin reintento. |
| CSV | Exige `latitude`, `longitude`, `acq_date` y `acq_time`. |
| Seguridad de errores | No muestra URL ni clave. |

Después de obtener el CSV, la normalización del dominio valida coordenadas y fecha UTC. La identidad determinista se usa para prevenir duplicación al persistir y publicar eventos EDA. Una observación, una evaluación experimental y una alerta son entidades diferenciadas; el adaptador no afirma una predicción o alerta de emergencia.

## Pruebas ejecutadas

El archivo `app/tests/test_firms_adapter.py` se ejecutó como parte de Pytest y cubre:

- falta de clave y rango de días inválido;
- composición de ruta Perú y codificación de clave;
- parseo de fixture CSV válido;
- reintentos ante error de red;
- rechazo de HTTP 4xx sin filtrar la clave;
- rechazo de CSV sin campos obligatorios o mayor a 10 MB.

La ejecución completa del backend del 27/11/2026 obtuvo 37 casos aprobados. Estas son pruebas con mocks y fixtures, no una consulta a NASA FIRMS.

## Estado de consulta externa

**Pendiente.** Se inspeccionó la configuración local sin imprimir sus valores y no había una clave NASA FIRMS disponible para usar de forma autorizada. Por tanto, no se efectuó tráfico real a NASA ni se almacenaron observaciones externas. Cuando haya una clave autorizada, haga una única consulta limitada de uno o dos días en un esquema temporal y registre fecha, producto, cantidad aceptada/rechazada y errores sin exponer la clave ni datos sensibles.

## Reproducción autorizada

```powershell
$env:NASA_FIRMS_MAP_KEY = '<clave-autorizada-solo-en-la-sesion>'
python -m pytest -q app/tests/test_firms_adapter.py
```

No use scripts de carga contra NASA FIRMS. Consulte la documentación oficial antes de habilitar la llamada real: [FIRMS API](https://firms.modaps.eosdis.nasa.gov/api/) y [guía de uso de la API](https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html).
