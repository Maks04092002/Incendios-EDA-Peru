# Plan de pruebas — Sprint 2

## Alcance y objetivo

Se valida el flujo de ingesta, persistencia PostGIS, mensajería, caché, API REST, WebGIS y controles de acceso. El plan conserva la trazabilidad con los criterios de aceptación de `05-especificaciones-sdd` y con los escenarios de calidad de Sprint 1.

| Nivel | Herramienta | Alcance |
| --- | --- | --- |
| Unidad frontend | Jest + React Testing Library | Cliente REST, normalización GeoJSON, filtros, carga, sesión y administración simulada |
| Integración REST | Jest + FastAPI | OpenAPI, salud, JWT, roles, ingesta demo, persistencia, consultas, exportación y errores 4xx |
| Unidad/integración backend | Pytest + pytest-cov | Reglas de dominio, PostGIS, caché Redis, broker, reintentos, CSV FIRMS y contratos |
| Exploratoria/API | Postman | Recorrido manual reproducible del contrato OpenAPI |
| Continua | GitHub Actions | Instalación limpia, Pytest, FastAPI aislada, Jest, cobertura y build |

## Entorno controlado

- PostgreSQL 16 con PostGIS 3.7 y Redis 7 se usan en contenedores locales o servicios de CI.
- Cada prueba que escribe persistencia crea un esquema `test_<uuid>` y lo elimina al finalizar.
- La API de integración usa una contraseña y un secreto JWT exclusivamente de prueba; ningún archivo versionado incluye claves, tokens o contraseñas reales.
- La fuente NASA FIRMS se simula en pruebas unitarias. No se hacen consultas masivas ni de carga al proveedor externo.

## Criterios de entrada y salida

Entrada: dependencias instaladas, base de pruebas disponible y variables `TEST_DATABASE_URL`/`TEST_REDIS_URL` configuradas cuando se ejecuta la integración backend. Para Jest de integración, la API debe responder en `API_BASE_URL`.

Salida: todas las pruebas seleccionadas terminan sin fallos, se guardan sus resúmenes de cobertura y se revisa que `npm run build` complete. Una prueba omitida por falta de entorno se registra como omitida, nunca como aprobada.

## Casos negativos incluidos

- Credenciales y JWT inválidos devuelven 401.
- El rol analista no puede cambiar configuración administrativa (403).
- Límites inválidos, intervalos invertidos y datos mal formados devuelven 422 o se rechazan antes de publicación.
- Un identificador de punto inexistente devuelve 404.
- RabbitMQ realiza `nack` al fallar los tres intentos del consumidor y enruta hacia dead letter exchange.
- Redis cae al repositorio sin ocultar el fallo de caché.

## Cobertura y exclusiones

Jest mide `App.jsx`, `Mapa.jsx`, `api.js` y `map-data.js`; MapLibre se simula para la prueba del componente y el arranque `main.jsx` queda fuera de la medición. Pytest cubre `app` con ramas y excluye solo `app/tests/*`, ya que esos archivos son el código de prueba y no producto. La cobertura JavaScript y Python se reportan separadas porque sus herramientas y métricas no son intercambiables.
