# Incendios EDA Perú

Proyecto académico de Arquitectura de Software (IS-488, UNSCH) para la vigilancia preventiva de incendios en el Perú. El WebGIS muestra focos de calor de SERFOR y NASA FIRMS para verificación en campo, junto con las zonas de peligro meteorológico que publica SENAMHI.

## Estado del Sprint 2

El incremento local se ha probado con PostgreSQL/PostGIS, RabbitMQ y Redis. La revisión del 4 de diciembre confirmó los seis módulos, la consulta real de NASA FIRMS y la integración REST. Los resultados y las validaciones pendientes se detallan en [ESTADO-SPRINT-2.md](ESTADO-SPRINT-2.md), [07-infraestructura](07-infraestructura/README.md), [08-pruebas](08-pruebas/README.md) y [09-validacion-atributos-calidad](09-validacion-atributos-calidad/README.md).

## Vigilancia automática del Perú

El backend consulta el visor de SERFOR cada 15 minutos. Con `NASA_FIRMS_MAP_KEY` en el servidor, consulta NASA FIRMS cada 30 minutos. Para SENAMHI consulta cada hora el índice meteorológico de incendios (FWI). El panel muestra la vigencia del producto y la hora peruana del último intento de consulta mientras espera el boletín del día. [Guía de monitoreo y operación](06-implementacion/README.md#vigilancia-automática-del-perú)

```mermaid
flowchart TB
  F["SERFOR y NASA FIRMS"] -->|Focos satelitales| A["FastAPI · vigilancia y consultas"]
  S["SENAMHI"] -->|Producto FWI| A
  A -->|PuntoCalorDetectado| X[(RabbitMQ)]
  X -->|Observaciones| R[Procesamiento]
  R -->|Evaluaciones y avisos| X
  X -->|Eventos| P[Persistencia]
  P -->|Guarda registros| DB[(PostgreSQL + PostGIS)]
  X -->|Alertas| N[Consumidor de alertas]
  N -->|Registra entregas simuladas| DB
  W["WebGIS · React y MapLibre"] -->|Consultas REST| A
  A -->|Lee registros y guarda el FWI| DB
  A -->|Caché de listados de focos| C[(Redis opcional)]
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
02-arquitectura-de-software/        Capas, componentes y decisiones de arquitectura
04-modelo-c4/                       Vistas de contexto, contenedores, componentes, código y secuencia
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

Las variables y comprobaciones de salud del entorno local están en la [guía de despliegue](07-infraestructura/DESPLIEGUE.md).

Para el despliegue previsto en Oracle Cloud, el Compose actual usa `postgis/postgis:16-3.7`, publicada para `linux/amd64`. Si se elige una VM Ampere A1 (ARM64), hará falta una instalación o imagen de PostGIS compatible con esa arquitectura. [Compose del proyecto](06-implementacion/compose.postgis.yml) · [Plataformas de la imagen en Docker Hub](https://hub.docker.com/v2/repositories/postgis/postgis/tags/16-3.7)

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
- El mapa permite superponer el FWI de SENAMHI sobre los focos. Quedan pendientes el cruce automático con áreas naturales protegidas, las notificaciones por canales externos, los objetivos de recuperación (RTO/RPO) y la validación científica de la evaluación de riesgo.

Las decisiones del Sprint 1 se conservan como línea base en [01-analisis-de-sistema](01-analisis-de-sistema/). Para una demostración guiada consulte [GUIA-DEMO-SPRINT-2.md](GUIA-DEMO-SPRINT-2.md).
