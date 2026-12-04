# Incendios EDA Perú

Proyecto académico de Arquitectura de Software (IS-488, UNSCH) para el monitoreo local de observaciones satelitales de puntos de calor, su evaluación experimental y la visualización geoespacial. Un punto de calor no confirma un incendio, y la evaluación implementada no es un modelo predictivo validado.

## Estado del Sprint 2

El incremento local se ha probado con PostgreSQL/PostGIS, RabbitMQ y Redis. La revisión del 4 de diciembre confirmó los seis módulos, la consulta real de NASA FIRMS y la integración REST. Los resultados y las validaciones pendientes se detallan en [ESTADO-SPRINT-2.md](ESTADO-SPRINT-2.md), [07-infraestructura](07-infraestructura/README.md), [08-pruebas](08-pruebas/README.md) y [09-validacion-atributos-calidad](09-validacion-atributos-calidad/README.md).

## Vigilancia automática del Perú

El backend consulta el visor geográfico de SERFOR para mostrar focos satelitales recientes y emitir avisos de revisión en el panel. Si el servidor tiene `NASA_FIRMS_MAP_KEY`, añade detecciones de NASA FIRMS cada 30 minutos. También consulta la vigilancia meteorológica FWI de SENAMHI y destaca las principales áreas de peligro alto, muy alto y extremo. Cada fuente muestra su estado y la hora de la última actualización. Los focos requieren verificación en campo y el peligro meteorológico describe condiciones favorables al fuego. [Guía de monitoreo y operación](06-implementacion/README.md#vigilancia-automática-del-perú)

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
Set-Location C:\Incendios-EDA-Peru\06-implementacion
$pg = Read-Host 'Contraseña PostgreSQL local' -AsSecureString
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', $pg).Password
docker compose -f compose.postgis.yml up -d
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
./scripts/preparar.ps1
docker compose --env-file .env.local -f compose.servicios.yml up -d
# Solo para crear la cuenta admin inicial de un esquema nuevo:
$admin = Read-Host 'Contraseña inicial de admin (12 a 128 caracteres)' -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $admin).Password
./scripts/iniciar.ps1 -Rol api
```

En tres terminales separadas, desde `C:\Incendios-EDA-Peru\07-infraestructura`, iniciar un consumidor por terminal después de que la API haya creado el administrador inicial:

```powershell
./scripts/iniciar.ps1 -Rol persistencia
./scripts/iniciar.ps1 -Rol procesamiento
./scripts/iniciar.ps1 -Rol alertas
```

Para el WebGIS:

```powershell
Set-Location C:\Incendios-EDA-Peru\06-implementacion\frontend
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
| Jest, 27/11, sin medir `Mapa.jsx` | 22 aprobadas | sentencias 87.93%, ramas 80.73%, funciones 79.06%, líneas 98.41% |
| Pytest | 37 aprobadas, 1 advertencia | sentencias 93.26%, ramas 72.87%, total combinado mostrado por coverage 89% |

El 2/12 se repitió Jest incluyendo `Mapa.jsx`: 18 pruebas aprobadas y 6 de integración omitidas al no iniciar una API aislada. La cobertura fue 79.1% de sentencias, 77.69% de ramas, 70.96% de funciones y 81.88% de líneas. La prueba del mapa simula MapLibre y no verifica WebGL ni la descarga de teselas en un navegador real.

Los resúmenes pequeños se conservan en Git; los reportes HTML y XML se generan localmente o como artefactos de CI. Véase [08-pruebas/RESULTADOS-PRUEBAS.md](08-pruebas/RESULTADOS-PRUEBAS.md).

## Resultados de infraestructura

Una comparación controlada de 30 lecturas iguales de cuatro registros redujo la media de 123.395 ms a 80.624 ms con Redis (34.66%). PostgreSQL/PostGIS ejecutó las consultas analizadas y usó los índices B-tree y GiST observados. El flujo real FastAPI → RabbitMQ → tres consumidores → PostgreSQL procesó una ingesta demo duplicada sin crear duplicados: 4 puntos, 4 evaluaciones y 1 alerta. Los detalles reproducibles, alcance y limitaciones están en [07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md](07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md).

## Calidad y CI

El workflow [ci.yml](.github/workflows/ci.yml) instala dependencias, usa PostGIS y Redis aislados, ejecuta Pytest, inicia una API temporal para integración Jest, compila el frontend y conserva artefactos de cobertura. El [run sobre `f5bf6bf`](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) terminó correctamente. Los escenarios k6 incluyen una progresión reproducible hasta 2,000 VUs, diferenciada de la carga realmente ejecutada. Consulte [09-validacion-atributos-calidad/INFORME-FINAL.md](09-validacion-atributos-calidad/INFORME-FINAL.md).

## Límites actuales

- NASA FIRMS funciona con una clave autorizada en el backend. Se verificó una consulta real limitada a Perú y se ejercitaron CSV, límites y reintentos con respuestas simuladas.
- La carga masiva y la comparación de varias instancias de consumidores no se declaran realizadas hasta contar con recursos y resultados de ejecución.
- Las capas territoriales oficiales, notificaciones reales, RTO/RPO y una evaluación de riesgo validada por el dominio quedan fuera de este incremento.

Las decisiones del Sprint 1 se conservan como línea base en [01-analisis-de-sistema](01-analisis-de-sistema/). Para una demostración guiada consulte [GUIA-DEMO-SPRINT-2.md](GUIA-DEMO-SPRINT-2.md).
