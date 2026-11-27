# Incendios EDA Perú

Proyecto académico de Arquitectura de Software (IS-488, UNSCH) para el monitoreo local de observaciones satelitales de puntos de calor, su evaluación experimental y la visualización geoespacial. Un punto de calor no confirma un incendio, y la evaluación implementada no es un modelo predictivo validado.

## Estado del Sprint 2

El incremento local está implementado y validado en PostgreSQL/PostGIS, RabbitMQ y Redis. Las pruebas automatizadas se ejecutaron el 27 de noviembre de 2026: Jest aprobó 22 pruebas y Pytest 37. Los resultados y límites se detallan en [ESTADO-SPRINT-2.md](ESTADO-SPRINT-2.md), [07-infraestructura](07-infraestructura/README.md), [08-pruebas](08-pruebas/README.md) y [09-validacion-atributos-calidad](09-validacion-atributos-calidad/README.md).

```mermaid
flowchart LR
  F[Fuente demo o NASA FIRMS] --> A[FastAPI / ingesta]
  A --> X[(RabbitMQ: incendios.eventos)]
  X --> P[Consumidor persistencia]
  X --> R[Consumidor procesamiento]
  R --> N[Consumidor alertas]
  P --> DB[(PostgreSQL + PostGIS)]
  R --> DB
  N --> DB
  W[WebGIS React + MapLibre] --> A
  A --> C[(Redis cache-aside)]
  C --> DB
```

La API REST sirve consultas, autenticación y administración. RabbitMQ transporta los eventos `PuntoCalorDetectado`, `EvaluacionRiesgoCalculada` y `AlertaGenerada`; los efectos persistidos son idempotentes por identidad de evento. Redis acelera únicamente consultas de puntos de calor, con TTL configurable de 15 segundos. No almacena credenciales, JWT ni datos administrativos.

## Tecnologías

| Área | Tecnología |
|---|---|
| API y reglas | Python, FastAPI, Pydantic |
| Eventos | RabbitMQ 4, AMQP, Pika |
| Datos | PostgreSQL 16, PostGIS 3.7 |
| Caché | Redis 7, cache-aside |
| WebGIS | React 18, Vite, MapLibre GL JS |
| Verificación | Jest, React Testing Library, Pytest, pytest-cov, Postman, k6 |

## Estructura relevante

```text
01-analisis-de-sistema/             Línea base de requisitos y escenarios
05-especificaciones-sdd/            Criterios de aceptación
06-implementacion/                  API, workers, WebGIS y contratos
07-infraestructura/                 Compose, scripts, análisis y evidencias
08-pruebas/                         Plan, matriz, Postman y coberturas
09-validacion-atributos-calidad/    Escenarios k6 y matriz de calidad
ESTADO-SPRINT-2.md                  Cumplimiento y pendientes
GUIA-DEMO-SPRINT-2.md               Secuencia de exposición
```

## Ejecución local

Requiere Docker Desktop, Python 3.12 o compatible, Node.js 24 o compatible y PowerShell. Las claves viven solo en archivos `.env.local`, que no se versionan.

```powershell
cd 07-infraestructura
./scripts/preparar.ps1
./scripts/iniciar.ps1

cd ../06-implementacion/backend
.\.venv\Scripts\Activate.ps1
$env:DATABASE_URL = 'postgresql://...'
$env:ADMIN_PASSWORD = 'definir-en-entorno-local'
$env:JWT_SECRET = 'definir-un-secreto-de-al-menos-32-caracteres'
$env:BROKER_MODE = 'rabbitmq'
$env:RABBITMQ_URL = 'amqp://...'
uvicorn app.main:app --host 127.0.0.1 --port 8001
```

En otra terminal, iniciar cada consumidor RabbitMQ:

```powershell
python -m app.worker persistencia
python -m app.worker procesamiento
python -m app.worker alertas
```

Para el WebGIS:

```powershell
cd 06-implementacion/frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

| Recurso | Dirección local predeterminada |
|---|---|
| Swagger | `http://127.0.0.1:8001/docs` |
| OpenAPI | `http://127.0.0.1:8001/openapi.json` |
| WebGIS Vite | `http://127.0.0.1:5173` |
| RabbitMQ Management | `http://127.0.0.1:15673` |
| PostgreSQL/PostGIS | `127.0.0.1:5434` |
| Redis | `127.0.0.1:6380` |

Consulta [07-infraestructura/DESPLIEGUE.md](07-infraestructura/DESPLIEGUE.md) para variables y comprobaciones de salud. Esta guía describe un entorno local, no un despliegue de producción.

## Pruebas y cobertura verificadas

```powershell
# Frontend: incluye integración REST si API_BASE_URL y credenciales de prueba están definidas
cd 06-implementacion/frontend
npm run test:coverage
npm run build

# Backend: usa TEST_DATABASE_URL y TEST_REDIS_URL de un entorno de prueba autorizado
cd ../backend
python -m pytest -q app/tests --cov=app --cov-branch
```

Resultados reales del 27/11/2026:

| Suite | Resultado | Cobertura |
|---|---:|---|
| Jest | 22 aprobadas | sentencias 87.93%, ramas 80.73%, funciones 79.06%, líneas 98.41% |
| Pytest | 37 aprobadas, 1 advertencia | sentencias 93.26%, ramas 72.87%, total combinado mostrado por coverage 89% |

Los resúmenes pequeños se conservan en Git; los reportes HTML y XML se generan localmente o como artefactos de CI. Véase [08-pruebas/RESULTADOS-PRUEBAS.md](08-pruebas/RESULTADOS-PRUEBAS.md).

## Resultados de infraestructura

Una comparación controlada de 30 lecturas iguales de cuatro registros redujo la media de 123.395 ms a 80.624 ms con Redis (34.66%). PostgreSQL/PostGIS ejecutó las consultas analizadas y usó los índices B-tree y GiST observados. El flujo real FastAPI → RabbitMQ → tres consumidores → PostgreSQL procesó una ingesta demo duplicada sin crear duplicados: 4 puntos, 4 evaluaciones y 1 alerta. Los detalles reproducibles, alcance y limitaciones están en [07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md](07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md).

## Calidad y CI

El workflow [ci.yml](.github/workflows/ci.yml) instala dependencias, usa PostGIS y Redis aislados, ejecuta Pytest, inicia una API temporal para integración Jest, compila el frontend y conserva artefactos de cobertura. El [run sobre `f5bf6bf`](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) terminó correctamente. Los escenarios k6 incluyen una progresión reproducible hasta 2,000 VUs, diferenciada de la carga realmente ejecutada. Consulte [09-validacion-atributos-calidad/INFORME-FINAL.md](09-validacion-atributos-calidad/INFORME-FINAL.md).

## Límites actuales

- NASA FIRMS real permanece pendiente de una clave autorizada; se probaron fixtures y mocks de CSV, límites, errores HTTP y reintentos.
- La carga masiva y la comparación de varias instancias de consumidores no se declaran realizadas hasta contar con recursos y resultados de ejecución.
- Las capas territoriales oficiales, notificaciones reales, RTO/RPO y una evaluación de riesgo validada por el dominio quedan fuera de este incremento.

Las decisiones del Sprint 1 se conservan como línea base en [01-analisis-de-sistema](01-analisis-de-sistema/). Para una demostración guiada consulte [GUIA-DEMO-SPRINT-2.md](GUIA-DEMO-SPRINT-2.md).
