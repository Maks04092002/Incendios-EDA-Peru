# 08. Pruebas automatizadas

Este apartado reúne la evidencia reproducible de pruebas del producto. Las pruebas de código viven junto a los módulos que validan: `06-implementacion/frontend/src` para Jest y `06-implementacion/backend/app/tests` para Pytest. Esta carpeta concentra el plan, matriz, colección Postman, resúmenes de cobertura y resultados.

## Revisión vigente

Consulte los [resultados del 8/12/2026](RESULTADOS-PRUEBAS.md), la [revisión de los 16 criterios de entrega](RUBRICA-ENTREGABLES.md) y el [estado del producto](../ESTADO-PRODUCTO.md) para los resultados, limitaciones y pendientes actuales. Los resultados fechados más abajo se conservan como historial y no son la cobertura actual.

## Ejecución local

En una instancia de pruebas de PostgreSQL/PostGIS y Redis, nunca sobre los datos de demostración del usuario:

```powershell
cd 06-implementacion/backend
$env:TEST_DATABASE_URL = 'postgresql://usuario:clave@127.0.0.1:5434/incendios'
$env:TEST_REDIS_URL = 'redis://:clave@127.0.0.1:6380/0'
python -m pytest -q app/tests --cov=app --cov-branch

cd ../frontend
$env:API_BASE_URL = 'http://127.0.0.1:8001'
$env:TEST_ADMIN_USER = 'admin'
$env:TEST_ADMIN_PASSWORD = '<clave-de-pruebas>'
npm run test:coverage
npm run build
npm run test:e2e
```

Las pruebas Pytest crean y eliminan únicamente esquemas `test_<uuid>`. Las pruebas Jest de integración requieren una API ya iniciada sobre un esquema aislado. Si `API_BASE_URL` no está definida, esa suite se omite para permitir pruebas unitarias sin servicios externos.

El recorrido Playwright requiere la API de prueba y el frontend compilado con `VITE_API_URL` apuntando a dicha API. GitHub Actions prepara ese entorno y comprueba login, consulta, exportación CSV y salida de sesión; su resultado queda pendiente de observarse después de integrar esta revisión.

## Resultados de la ejecución del 27/11/2026

| Suite | Resultado | Cobertura |
| --- | ---: | --- |
| Jest, unidad e integración REST | 22 aprobadas | 87.93% sentencias, 80.73% ramas, 79.06% funciones, 98.41% líneas |
| Pytest, unidad e integración PostgreSQL/Redis | 37 aprobadas, 1 advertencia de deprecación | 93.26% sentencias, 72.87% ramas; `coverage.py` total combinado 89% |
| Build Vite | aprobado | compilación completada |

Los informes completos HTML, LCOV y XML se mantienen como artefactos locales o de CI. Solo los resúmenes JSON pequeños se versionan.

El 4/12/2026 se registraron **56 pruebas Pytest** con PostGIS y Redis, y **25 pruebas Jest** con la integración REST habilitada. La cobertura del frontend de esa ejecución alcanzó 79.43% de líneas. El resumen Jest enlazado se actualizó con la medición del 8/12; el resumen Pytest conserva su corte histórico.

El 2/12/2026 se amplió la medición para incluir `Mapa.jsx`: 18 pruebas aprobadas, 6 integraciones omitidas sin API aislada, y cobertura de 79.1% sentencias, 77.69% ramas, 70.96% funciones y 81.88% líneas. La tabla anterior conserva las cifras históricas del 27/11, que excluían el mapa. Véase [Resultados](RESULTADOS-PRUEBAS.md).

El 4/12/2026, Newman aprobó las 16 solicitudes y 16 aserciones de la colección. Para reproducir el recorrido, carga puntos demo antes de la solicitud 04 y configura `analyst_token` con una cuenta analista de prueba antes de la solicitud 16. Ejecuta la ingesta 07 en un esquema aislado.

## Contenido

- [Plan de pruebas](PLAN-DE-PRUEBAS.md)
- [Matriz de pruebas](MATRIZ-DE-PRUEBAS.md)
- [Resultados](RESULTADOS-PRUEBAS.md)
- [Colección Postman](postman/Incendios-EDA-Peru.postman_collection.json)
- [Entorno Postman de ejemplo](postman/Incendios-EDA-Peru.local.example.postman_environment.json)
- [Resumen Jest](cobertura/jest/coverage-summary.json)
- [Resumen Pytest](cobertura/pytest/coverage-summary.json)

La automatización se define en [`.github/workflows/ci.yml`](../.github/workflows/ci.yml). Sus variables contienen valores de prueba y el workflow publica reportes como artefactos de GitHub Actions. El [run sobre `f5bf6bf`](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) terminó correctamente el 27/11/2026.
