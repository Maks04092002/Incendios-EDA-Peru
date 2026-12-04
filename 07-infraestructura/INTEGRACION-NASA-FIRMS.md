# Integración NASA FIRMS

## Alcance del adaptador

`NASAFirmsAdapter` solicita un CSV del producto `VIIRS_NOAA20_NRT` mediante la API por área de NASA. Conserva las observaciones dentro del contorno de Perú. La vigilancia consulta los últimos dos días cada 30 minutos a partir del arranque de la API. La variable `NASA_FIRMS_MAP_KEY` se configura como secreto del proceso. [Documentación de NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area/)

| Control | Implementación |
| --- | --- |
| Clave requerida | El panel indica «Sin configurar» hasta que el backend tenga la clave. |
| Límite geográfico | Consulta acotada a `-82,-19,-68,1` en orden oeste, sur, este y norte, seguida de intersección con el contorno de Perú. |
| Ventana | 1 a 5 días, validada antes de la petición. |
| Timeout | 25 segundos. |
| Tamaño máximo | 10 MB de CSV. |
| Reintentos | Hasta 3 ante red, timeout, HTTP 429 o 5xx. |
| Errores no transitorios | HTTP 4xx se rechaza sin reintento. |
| CSV | Exige `latitude`, `longitude`, `acq_date` y `acq_time`. |
| Seguridad de errores | No muestra URL ni clave. |

La normalización del dominio valida coordenadas y fecha UTC. La identidad determinista previene registros duplicados entre consultas. El panel muestra los focos y emite avisos de revisión para confianza nominal o alta. Fuentes como SERFOR y FIRMS pueden reportar el mismo foco, por lo que ambos registros representan observaciones.

El contorno de Perú procede de Natural Earth, escala 1:10 millones, y está incluido en `app/fixtures/limite_peru.geojson`. [Datos y licencia de Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/)

## Pruebas

El archivo `app/tests/test_firms_adapter.py` se ejecutó como parte de Pytest y cubre:

- falta de clave y rango de días inválido;
- composición de la consulta por área y codificación de clave;
- exclusión de puntos en países vecinos y en el mar;
- parseo de fixture CSV válido;
- reintentos ante error de red;
- rechazo de HTTP 4xx sin filtrar la clave;
- rechazo de CSV sin campos obligatorios o mayor a 10 MB.

## Activación

Solicita la clave en NASA FIRMS y guárdala como `NASA_FIRMS_MAP_KEY` en los secretos del backend. Reinicia la API y comprueba el estado en la sección de fuentes del panel. [Solicitud de clave FIRMS](https://firms.modaps.eosdis.nasa.gov/api/map_key/)

Los scripts de infraestructura cargan esta variable opcional desde `07-infraestructura/.env.local`, que Git ignora.

Para probar en una sesión local de PowerShell 7, introduce la clave mediante un prompt enmascarado y arranca el backend desde la misma terminal.

```powershell
$env:NASA_FIRMS_MAP_KEY = Read-Host -Prompt 'Clave NASA FIRMS' -MaskInput
```

No use scripts de carga contra NASA FIRMS. Consulte la documentación oficial antes de habilitar la llamada real: [FIRMS API](https://firms.modaps.eosdis.nasa.gov/api/) y [guía de uso de la API](https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html).
