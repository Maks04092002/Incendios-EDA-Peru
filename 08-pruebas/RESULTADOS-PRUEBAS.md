# Resultados de pruebas

## Arranque del servidor del 15/12/2026

El [ensayo de Docker Compose](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49469450414) inició FastAPI en perfil operacional, PostGIS, Redis y tres consumidores RabbitMQ en GitHub Actions. Verificó `/api/live`, `/api/ready`, CORS para un origen de prueba, rechazo sin sesión, inicio de sesión y persistencia de cuatro focos demo con al menos una evaluación. El mismo día se comprobó la [API pública de Azure](https://incendios-eda-api.northcentralus.cloudapp.azure.com/api/ready), la aceptación del origen `https://incendiosedaperu.dev` y el inicio de sesión desde el dominio. [Informe final](../INFORME-FINAL.md)

## Carga aislada del 15/12/2026

GitHub Actions completó tres etapas k6 de diez segundos con 1, 10 y 50 usuarios virtuales. Cada etapa consultó una página de 100 observaciones sobre un conjunto de 5.000 puntos sintéticos en PostGIS. Pasaron las comprobaciones de respuesta HTTP 200, formato y longitud de página, y los umbrales configurados de la prueba. El artefacto `informes-pruebas` contiene los JSON de k6, el plan SQL y la descripción del entorno.

El ensayo mide una consulta paginada en un runner de GitHub. La carga objetivo de 2.000 usuarios, la capacidad del servidor público y la comparación entre réplicas de consumidores quedan pendientes. [Ejecución y artefactos](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49468449100)

## Revisión del 14/12/2026

- Jest: 45 pruebas aprobadas, 6 omitidas y 1 suite omitida por requerir la API aislada. Cobertura frontend: 70,36 % sentencias, 63,83 % ramas, 65,54 % funciones y 76,41 % líneas.
- `npm run build` y `npm run build:cloudflare`: compilación aprobada. Vite mantiene una advertencia de bundle del mapa mayor a 500 kB; esta ejecución no valida conectividad con una API pública.
- GitHub Actions del [commit `7c9a6ac`](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924) pasó: 106 pruebas Pytest con 77 % de cobertura backend, suite Jest con API aislada, un flujo Playwright de extremo a extremo y compilación Cloudflare Pages. Se limitó `CORS_ORIGINS` HTTP al proceso local de prueba para no contaminar los tests del perfil operacional.
- La evaluación de criterios y pendientes está en [RUBRICA-ENTREGABLES.md](RUBRICA-ENTREGABLES.md). La carga k6 alta y las sesiones de usabilidad siguen pendientes. La verificación pública posterior se registra en el apartado del 15/12.

## Revisión del 8/12/2026

- Pytest: 102 pruebas aprobadas con PostgreSQL/PostGIS, Redis y RabbitMQ. Las tres pruebas AMQP utilizaron un vhost exclusivo que se eliminó al finalizar. No se midió cobertura de backend en esta ejecución; se observaron advertencias de deprecación de Starlette y Pika.
- Jest de componentes y funciones: 45 pruebas aprobadas, incluidas pruebas nuevas de búsqueda territorial y reintento meteorológico. Las seis pruebas REST se ejecutaron por separado contra una API y un esquema PostgreSQL aislados y aprobaron; se retiró el esquema al finalizar.
- Cobertura Jest con el conjunto completo de archivos configurado: 70,36 % de sentencias, 63,83 % de ramas, 65,54 % de funciones y 76,41 % de líneas. Es una medición local de frontend que usa componentes simulados; no verifica WebGL ni equivale a una evaluación de usabilidad.
- La compilación para Cloudflare Pages terminó correctamente con un origen HTTPS de ejemplo, sin probar una API pública real. Vite informó que el paquete del mapa supera 500 kB.
- Se actualizó CI para crear un vhost RabbitMQ exclusivo, ejecutar la suite AMQP y comprobar la compilación de Cloudflare. Esa modificación aún debe ejecutarse en GitHub Actions.

## Resultados históricos del 27/11/2026

## Resultado consolidado

| Verificación | Resultado |
| --- | --- |
| `npm run test:coverage` con API de pruebas | 4 suites, 22 pruebas aprobadas, 0 omitidas |
| Jest: sentencias / ramas / funciones / líneas | 87.93% / 80.73% / 79.06% / 98.41% |
| `python -m pytest -q app/tests --cov=app --cov-branch` | 37 aprobadas, 1 advertencia de deprecación de Starlette |
| Pytest: sentencias / ramas / total combinado | 93.26% / 72.87% / 89% |
| `npm run build` | aprobado; Vite emitió la advertencia habitual por tamaño de bundle de MapLibre |

Esos porcentajes históricos de Jest solo incluían `App.jsx`, `api.js` y `map-data.js`: omitían `Mapa.jsx`, donde posteriormente se detectó una regresión. No representan la cobertura de todo el frontend.

## Revisión del 2/12/2026

Se restauró la configuración de MapLibre y se añadió una prueba del componente con MapLibre simulado. Jest aprobó **18 pruebas** y omitió **6 de integración** porque no se inició una API aislada para esta revisión. El build Vite terminó correctamente. La cobertura, ahora incluyendo `Mapa.jsx`, fue **79.1%** de sentencias, **77.69%** de ramas, **70.96%** de funciones y **81.88%** de líneas. La prueba simulada no comprueba WebGL ni la descarga real de teselas en un navegador. El resumen JSON refleja esta ejecución; debe repetirse la integración sobre una API y esquema de pruebas aislados.

La ejecución focalizada del backend aprobó **11 pruebas** del adaptador NASA con respuestas simuladas y de expiración del servicio JWT. Incluye HTTP 429, 500, 503, timeout y comprobación de que el error no expone la clave. No se repitió la suite completa de backend con PostgreSQL y Redis para esta revisión.

## Integración ejecutada

La suite Jest se ejecutó contra FastAPI en `127.0.0.1:8001`, con PostgreSQL/PostGIS y tres consumidores RabbitMQ apuntando a un esquema temporal. Se autenticó un administrador de prueba, se creó un analista, se verificó 403 administrativo, se ejecutó dos veces la ingesta demo y se confirmó la persistencia idempotente de 4 puntos, 4 evaluaciones y 1 alerta. Al terminar, las colas estaban sin mensajes pendientes ni no confirmados.

Pytest creó esquemas temporales por caso y el test Redis real generó una clave con namespace UUID que eliminó al finalizar. Las pruebas no alteraron el esquema operativo `incendios`.

## Informes

- [Resumen Jest](cobertura/jest/coverage-summary.json): medición del 8/12/2026.
- [Resumen Pytest](cobertura/pytest/coverage-summary.json): medición histórica, anterior a esta revisión.
- Los HTML/LCOV/XML completos son ignorados por Git y se publican como artefactos desde CI.

## Pendientes

- La colección Postman está preparada, pero Newman no se instaló ni se ejecutó en esta máquina.
- GitHub Actions procesó correctamente el [run de la corrección CI](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) sobre `f5bf6bf`.
