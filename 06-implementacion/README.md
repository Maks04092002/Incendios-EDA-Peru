# 06. Implementación de la arquitectura de software

> **Estado vigente RC4:** ver [revisión del producto](../ESTADO-PRODUCTO.md). SERFOR, NASA FIRMS y SENAMHI se comprobaron en la instalación local. M6 ofrece restablecimiento asistido por administrador y cambio de clave autenticado. Las frases históricas que presentan estas funciones como pendientes no describen RC4.

## Vigencia en PRODUCT-RC3 · 07/12/2026

El paquete vigente incluye instrucciones relativas a la raíz extraída, dependencias bloqueadas e instalación Windows. La API usa perfiles desarrollo/operacional. Los endpoints se enumeran en el catálogo, y los eventos derivados de M3 usan transactional outbox. Para arranque aislado, consultar el manual incluido en la raíz del paquete.

[Estado del producto](../ESTADO-PRODUCTO.md) · [Guía de despliegue](../operacion/DESPLIEGUE-CLOUDFLARE.md) · [OpenAPI](openapi.json)

> El texto original que sigue conserva compromisos, fecha y referencias de su corte. Las afirmaciones de estado de ese corte se leen con la nota de vigencia anterior.

**Proyecto:** Incendios EDA Perú.
**Versión:** 0.2.0 — incremento con persistencia PostgreSQL/PostGIS.  
**Estado:** incremento funcional local validado el 27/11/2026; PostgreSQL/PostGIS, FastAPI, Swagger, autenticación, ingesta demo, consulta, WebGIS, RabbitMQ y Redis comprobados en un entorno aislado. No es un despliegue productivo.

> **Nota de vigencia.** Este documento conserva el diseño y las instrucciones del incremento inicial. Sus referencias a validaciones “pendientes” describen un estado anterior. La evidencia vigente está en [Estado del producto](../ESTADO-PRODUCTO.md), [Infraestructura](../07-infraestructura/README.md), [Pruebas](../08-pruebas/README.md) y [Calidad](../09-validacion-atributos-calidad/README.md).

## 1. Objetivo y alcance

Llevar los seis módulos del Sprint 1 y las especificaciones de la carpeta 05 a código ejecutable. Este incremento aplica EDA y Clean Architecture, ofrece una API REST y un cliente WebGIS. No reemplaza el boilerplate académico ni modifica las carpetas 01 a 05. PostgreSQL/PostGIS es el único motor desde este incremento. RabbitMQ y Redis se validaron en 07. La guía exige Jest, cobertura y validación de calidad: las pruebas Pytest aquí incluidas se complementan con el entregable Jest y la matriz de 08/09.

**Advertencia:** las observaciones de calor no confirman incendios. La evaluación demo no es un modelo científico ni debe usarse para decisiones de emergencia. Los datos de prueba son ficticios. Los avisos operativos se presentan en el panel.

## Vigilancia automática del Perú

El servicio comienza a consultar las fuentes tras arrancar FastAPI. Las actualizaciones usan el mismo PostGIS que la API. Configura `VIGILANCIA_AUTOMATICA=0` para desactivar el proceso en un entorno de pruebas.

| Señal | Fuente | Consulta | Visualización |
|---|---|---|---|
| Focos de calor detectados por satélite | [Visor de incendios forestales de SERFOR](https://geo.serfor.gob.pe/geoservicios/rest/services/Visor/Incendios_Forestales/MapServer/0) | Cada 15 minutos | Puntos de calor y avisos de revisión durante el monitoreo |
| Focos de calor VIIRS NOAA-20 | [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area/) | Cada 30 minutos con clave | Puntos de calor en Perú y avisos de revisión para detecciones de confianza nominal o alta |
| Peligro meteorológico de incendio | [Geoportal IDESEP de SENAMHI](https://idesep.senamhi.gob.pe/geovisoridesep/go?accion=INICIO) | Cada hora | Hasta 12 áreas principales por cada nivel alto, muy alto y extremo, con rango y vigencia del producto FWI |

La aplicación limita su monitoreo al Perú. SERFOR publica observaciones satelitales que requieren verificación. SENAMHI publica el peligro meteorológico que describe condiciones favorables para la propagación del fuego. La detección depende de los sobrevuelos y los tiempos de publicación de los proveedores.

- `GET /api/vigilancia` requiere autenticación y devuelve el estado de las fuentes y el producto preventivo vigente. El panel refresca su lectura cada 30 segundos.
- Una consulta fallida mantiene la última información útil y reintenta después de cinco minutos. Los productos preventivos vencidos se retiran del mapa.
- Antes del despliegue, habilita PostGIS y aplica las migraciones, incluidas las de vigilancia. Configura acceso HTTPS saliente a `geo.serfor.gob.pe` e `idesep.senamhi.gob.pe`. En instalaciones con un pooler de PostgreSQL, configura `DATABASE_URL` para conexión directa o pooling por sesión. Así se coordinan las réplicas sin repetir consultas.
- En modo RabbitMQ, inicia los consumidores de persistencia y procesamiento para que las observaciones y los avisos aparezcan en el panel. SERFOR y SENAMHI son fuentes públicas. Para habilitar FIRMS en el servidor, configura el secreto `NASA_FIRMS_MAP_KEY`, permite HTTPS saliente a `firms.modaps.eosdis.nasa.gov` y reinicia la API. [Integración de NASA FIRMS](../07-infraestructura/INTEGRACION-NASA-FIRMS.md)

## 2. Estructura

```text
06-implementacion/
├── README.md
├── TRAZABILIDAD.md
├── compose.postgis.yml
├── .env.example
├── openapi.json
├── contratos-eventos/
│   ├── README.md
│   ├── evento-v1.schema.json
│   └── tres ejemplos JSON
├── backend/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── requirements-rabbitmq.txt
│   ├── RESULTADOS-PRUEBAS.md
│   └── app/
│       ├── dominio/         # modelos y estrategia
│       ├── aplicacion/      # puertos, casos de uso
│       ├── adaptadores/     # REST, fuentes, notificación
│       ├── infraestructura/ # postgres_repo.py, migraciones SQL, brokers, seguridad, composición
│       ├── fixtures/       # CSV ficticio
│       ├── tests/          # comprobaciones iniciales
│       ├── main.py         # API FastAPI
│       └── worker.py       # consumidor RabbitMQ opcional
└── frontend/
    ├── package.json
    ├── index.html
    └── src/                # React, MapLibre GL JS, API y CSS
```

## 3. Arquitectura implementada

```mermaid
flowchart LR
    F[Fixture CSV o NASA FIRMS] --> M1[M1 Ingesta]
    M1 -->|PuntoCalorDetectado| B[Broker por puerto]
    B -->|Tres tipos de evento| M2[M2 Persistencia]
    B -->|PuntoCalorDetectado| M3[M3 Evaluación]
    M3 -->|EvaluacionRiesgoCalculada o AlertaGenerada| B
    B -->|AlertaGenerada| M5[M5 Notificación simulada]
    M2 --> DB[(PostgreSQL + PostGIS)]
    M5 -->|Estado simulado| DB
    M4[M4 React MapLibre] -->|REST| API[FastAPI]
    API -->|Consulta| DB
    M6[M6 Administración] -->|JWT y permisos| API
```

**EDA:** los productores publican eventos, no llaman directamente a otros casos de uso de módulos consumidores. `BrokerLocal` guarda entregas por suscripción en una cola SQL; `WorkerLocal` las procesa en un hilo separado, de manera asíncrona respecto al endpoint. Se inicia un único worker local; no ejecutar varios procesos Uvicorn en este modo. El adaptador RabbitMQ usa exchange topic, colas durables, mensajes persistentes, publisher confirms, ACK tras el handler, reintentos acotados y dead-letter exchange. El flujo distribuido fue validado con una API y tres consumidores temporales; consulte [07](../07-infraestructura/VALIDACION-RABBITMQ.md). No es un despliegue distribuido de producción validado.

**Clean Architecture:** dominio y aplicación no importan FastAPI, PostgreSQL, RabbitMQ ni React. Los adaptadores implementan los puertos y la composición conecta implementaciones. La API administrativa aún coordina parte de la lógica directamente con el repositorio/seguridad; refactorizar a casos de uso y puertos administrativos en la siguiente iteración si crece el alcance.

| Patrón o principio | Aplicación concreta |
|---|---|
| Adapter / SRP | `FixtureSatelitalAdapter`, `NASAFirmsAdapter`, `NotificadorSimulado` |
| Strategy / OCP | `IEstrategiaEvaluacionRiesgo`, `EstrategiaExperimental` |
| Repository / DIP | `IPuntoCalorRepository`, `IPuntoCalorConsulta`, `PostgresRepository` |
| Publish/Subscribe | `IEventPublisher`, `BrokerLocal`, `RabbitMQPublisher` |
| ISP | Interfaces separadas para publicar, consultar, persistir y notificar |
| LSP | Adaptadores intercambiables por contrato; pruebas adicionales necesarias con RabbitMQ y PostGIS |

## 4. Módulos funcionales

| Módulo | Incremento implementado |
|---|---|
| M1 | Fuente ficticia, adaptador NASA CSV opcional, validación, identidad estable y publicación |
| M2 | Persistencia PostgreSQL/PostGIS, deduplicación, consultas históricas, correlación por ID |
| M3 | Estrategia versionada demo-1, resultado NO_EVALUADO ante falta de datos o fuente real |
| M4 | API de consulta, detalle, exportación CSV y cliente React/MapLibre con vista satelital (funcionamiento local reportado) |
| M5 | Evento y canal simulado; estado idempotente por ID de alerta |
| M6 | JWT, hash PBKDF2 con sal, roles admin/analista, usuarios, parámetros y auditoría |

Regla de ensayo: únicamente la fuente `FIXTURE_DEMO` puede recibir un nivel. Confianza `l`→BAJO, `n`→MEDIO, `h`→ALTO; dato ausente→NO_EVALUADO. Solo ALTO con alertas_demo activadas produce `AlertaGenerada`. NASA real siempre queda NO_EVALUADO en esta versión. Los niveles no representan riesgo científico. Activa la configuración **antes de la primera ingesta**, pues la deduplicación local no reevalúa observaciones ya procesadas. El cambio de regla/reprocesamiento debe ser una operación explícita futura.

## 5. Ejecución en Windows / PowerShell

Requisitos: Python 3.11 o superior (verificado con 3.13.5), Node.js 22 y npm para el frontend, acceso a Internet para instalar dependencias. Requiere PostgreSQL con PostGIS habilitado. Docker Desktop con Compose es una opción local; también puedes usar una instancia existente. RabbitMQ es opcional para esta primera verificación (modo local de eventos, no de almacenamiento). Trabaja desde la raíz del repositorio.

### Terminal 1: PostgreSQL y backend

Abre Docker Desktop si usas la opción de contenedor. En PowerShell, desde la raíz:

```powershell
cd C:\Incendios-EDA-Peru\06-implementacion
$seguraDB = Read-Host 'Contraseña del usuario PostgreSQL (local)' -AsSecureString
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', $seguraDB).Password
docker compose -f compose.postgis.yml up -d
# Esperar a que postgres figure healthy antes de continuar
docker compose -f compose.postgis.yml ps
docker compose -f compose.postgis.yml exec postgres psql -U incendios -d incendios -P pager=off -c "SELECT PostGIS_Full_Version();"
$clave = [Uri]::EscapeDataString($env:POSTGRES_PASSWORD)
$env:DATABASE_URL = "postgresql://incendios:${clave}@127.0.0.1:5434/incendios"
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$segura = Read-Host 'Contraseña del administrador de la aplicación (12 a 128 caracteres)' -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $segura).Password
$env:JWT_SECRET = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$env:BROKER_MODE = 'local'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

La contraseña PostgreSQL es distinta de la contraseña de la cuenta `admin` de la aplicación. Si el volumen ya existe, PostgreSQL conserva su contraseña inicial; no elimines el volumen para solucionar un error de acceso. La variable `DATABASE_URL` se lee del proceso; `.env.example` es referencia, no se carga automáticamente. No publiques claves ni bases de datos. Para una instancia existente, usa su `DATABASE_URL` y comprueba que la extensión `postgis` esté habilitada (el administrador puede habilitarla mediante `CREATE EXTENSION IF NOT EXISTS postgis`). El usuario de aplicación debe poder crear el esquema `incendios` para la primera migración. En producción, aplicar las migraciones con un rol autorizado, otorgar permisos mínimos al rol de servicio y definir `DB_AUTO_MIGRATE=0`. El esquema predeterminado es `incendios` (`DB_SCHEMA`). La API crea tablas e índices con `001_inicial.sql` y registra la migración en `schema_migrations`.

- Swagger: http://127.0.0.1:8001/docs
- OpenAPI: http://127.0.0.1:8001/openapi.json
- Salud: http://127.0.0.1:8001/api/health (comprueba conexión y extensión, no el broker).

### Persistencia y diseño espacial

El repositorio almacena observaciones, evaluaciones y alertas en `registros`, con clave primaria `(tipo,id)`. Las relaciones lógicas por `punto_id` admiten eventos fuera de orden; no se fuerza una clave foránea inmediata al punto. Los datos complementarios se conservan en JSONB, las fechas en TIMESTAMPTZ, y las coordenadas generan `geometry(Point,4326)` en el orden longitud, latitud. Las consultas de extensión utilizan `ST_Intersects` con `ST_MakeEnvelope`; el índice GiST es candidato a acelerar las búsquedas, no una mejora medida. Los parámetros SQL se enlazan con Psycopg. Los registros administrativos, notificaciones y entregas locales conservan tablas independientes. Los inserts idempotentes utilizan `ON CONFLICT`. No se implementa todavía una garantía distribuida de exactamente una vez.

### Terminal 2: WebGIS

```powershell
cd C:\Incendios-EDA-Peru\06-implementacion\frontend
npm ci # si package-lock.json existe y está sincronizado; si no, npm install
$env:VITE_API_URL = "http://127.0.0.1:8001"
npm run build
npm run dev
```

Abre http://127.0.0.1:5173 e inicia sesión con `admin`. La vista satelital utiliza NASA GIBS Blue Marble (mosaico de referencia, no imágenes en vivo); la alternativa de calles utiliza OpenStreetMap. Ambas requieren Internet y atribución. La actualización cada 30 segundos consulta los registros existentes; no inicia otra adquisición satelital. El mapa representa la página actual (hasta 100 puntos), no toda la base. Mantener `package.json` y `package-lock.json` sincronizados e incluir ambos en Git. La importación de MapLibre 6 utiliza exportaciones de espacio de nombres y configura el worker de Vite. Véase [decisión cartográfica](ADR-06-01-visualizacion.md) y [guía WebGIS](frontend/README-MAPLIBRE.md).

## 6. Demostración desde Swagger

1. `POST /api/auth/login`: `{"usuario":"admin","password":"TU_CONTRASEÑA"}`. Copiar únicamente `access_token` en Authorize (sin anteponer Bearer; Swagger lo agrega).
2. `PATCH /api/admin/configuracion`: `{"alertas_demo":true}` si deseas demostrar M5. Hacerlo antes de la primera ingesta.
3. `POST /api/ingesta`: `{"fuente":"demo","dias":1}`. Esperado en una base vacía: HTTP 202, 4 publicaciones aceptadas y 1 registro rechazado.
4. `GET /api/ingesta/estado`: esperar que no haya PENDIENTE y que FALLIDO sea cero/ausente. Si activaste alertas previamente: 14 entregas PROCESADO (8 de observación, 4 de evaluación, 2 de alerta). Sin alertas: 12. Entregas no equivalen a número de puntos.
5. `GET /api/puntos-calor`: cuatro puntos. `GET /api/evaluaciones`: cuatro evaluaciones, una NO_EVALUADO. `GET /api/alertas`: una SIMULADA si el paso 2 fue realizado antes de la primera ingesta.
6. Repetir la ingesta: los cuatro puntos se conservan sin duplicados. La cifra publicada indica aceptaciones del puerto, no inserciones nuevas.
7. Filtrar por `desde=2026-11-21T00:00:00Z` y `hasta=2026-11-21T23:59:59Z`: dos puntos. Exportar CSV con esos filtros. Probar un ID no existente: 404.
8. Crear un usuario `analista`, iniciar sesión con él y comprobar que una operación administrativa devuelve 403.

Los pasos de salud, autenticación, publicación de cuatro eventos (un rechazo) y consulta HTTP 200 ya se observaron en Windows. Los conteos completos, deduplicación, alertas y demás resultados deben respaldarse con sus evidencias específicas. Si hay datos previos, los conteos pueden diferir. Para repetir de manera aislada usa una base de pruebas o un esquema nuevo mediante `DB_SCHEMA`; no borres datos que quieras conservar.

### Endpoints

| Método | Ruta | Acceso |
|---|---|---|
| GET | `/api/health` | Público local |
| POST | `/api/auth/login` | Público local |
| POST | `/api/ingesta` | Admin |
| GET | `/api/ingesta/estado` | Admin |
| GET | `/api/puntos-calor` | Autenticado |
| GET | `/api/puntos-calor/exportar` | Autenticado |
| GET | `/api/puntos-calor/{id}` | Autenticado |
| GET | `/api/evaluaciones` | Autenticado |
| GET | `/api/alertas` | Autenticado |
| GET | `/api/capas` | Autenticado |
| GET, POST | `/api/admin/usuarios` | Admin |
| PATCH | `/api/admin/usuarios/{nombre}` | Admin |
| GET, PATCH | `/api/admin/configuracion` | Admin |
| GET | `/api/admin/auditoria` | Admin |

Los contratos OpenAPI se generan desde FastAPI y están disponibles en `openapi.json`. Los códigos 401, 403, 404, 422 y 503 tienen significado según la operación; la documentación de respuestas de error se ampliará durante la validación final.

La exportación usa los filtros de la consulta y admite hasta 10 000 filas. Descarga un CSV UTF-8 con BOM y `sep=;` para que Excel en español abra cada campo en su columna. Incluye `fecha_local` y `hora_local` de Perú, coordenadas con cinco decimales, confianza legible y `N/A` en métricas ausentes. Ordena por fecha local y FRP descendentes. Si NASA FIRMS y SERFOR informan el mismo lugar (a cuatro o cinco decimales) el mismo día local, conserva la fila de NASA FIRMS **solo en el archivo exportado**; los registros originales permanecen en la base de datos. La hora `05:00:00Z` de SERFOR se muestra como «No especificada».

## 7. NASA FIRMS y modo RabbitMQ

La vigilancia de NASA FIRMS comienza al arrancar la API con `NASA_FIRMS_MAP_KEY`. Solicita el producto `VIIRS_NOAA20_NRT` mediante la API por área y conserva los focos dentro del límite peruano. Se mantiene la consulta puntual de uno a cinco días mediante `fuente: nasa` en Swagger. [Integración de NASA FIRMS](../07-infraestructura/INTEGRACION-NASA-FIRMS.md)

RabbitMQ: `requirements-rabbitmq.txt` instala el cliente pika. Con el broker disponible, definir `RABBITMQ_URL`, `BROKER_MODE=rabbitmq`, una `DATABASE_URL` común y el mismo `DB_SCHEMA` entre procesos y las variables de autenticación apropiadas. Iniciar API y tres procesos mediante `python -m app.worker persistencia`, `python -m app.worker procesamiento` y `python -m app.worker alertas`. La configuración distribuida, publicación, entrega, ACK, persistencia e idempotencia se validaron en 07; la reentrega de un mensaje fallido está cubierta por prueba automatizada y queda pendiente la recuperación real medida. La conexión por publicación es deliberadamente simple; evaluar reutilización de conexiones y límites de capacidad antes de pruebas de carga. Para el despliegue, usar RabbitMQ real, PostgreSQL/PostGIS y una clave JWT persistente; revisar conexiones, TLS y permisos antes de publicar.

## 8. Pruebas iniciales

Para las pruebas de integración crea una base separada. Desde la carpeta `06-implementacion` y con el contenedor activo:

```powershell
docker compose -f compose.postgis.yml exec postgres createdb -U incendios incendios_test
docker compose -f compose.postgis.yml exec postgres psql -U incendios -d incendios_test -c "CREATE EXTENSION IF NOT EXISTS postgis;"
$clave = [Uri]::EscapeDataString($env:POSTGRES_PASSWORD)
$env:TEST_DATABASE_URL = "postgresql://incendios:${clave}@127.0.0.1:5434/incendios_test"
cd backend
.\.venv\Scripts\python.exe -m pytest -q app/tests -rs
```

Si `incendios_test` ya existe, omitir `createdb`. Configurar la contraseña del contenedor en esta terminal si no está definida. Las pruebas generan un esquema aislado por caso y eliminan solo ese esquema. Sin `TEST_DATABASE_URL`, nueve pruebas se omiten explícitamente; no equivale a aprobar la integración. Ver [resultados ejecutados](backend/RESULTADOS-PRUEBAS.md) y [cierre del incremento](CIERRE-06.md). Estas pruebas Pytest no sustituyen Jest. En 08 se prepararán Jest contra la API/cliente y GitHub Actions; confirmar con la docente el requisito de pruebas unitarias de backend.

## 9. Limitaciones y trabajo pendiente

- 07: completar la validación de infraestructura PostgreSQL/PostGIS, analizar índices y consultas mediante EXPLAIN ANALYZE, evaluar conexiones/pool, Redis/caché y comparar rendimiento; configurar broker y servicios en entorno reproducible.
- RabbitMQ: probar publicación/ACK, fallos, reconexión, DLQ, y estrategia de recuperación tras fallos parciales. El modo local tiene un solo worker y retiene fallos; no constituye una garantía de entrega exactamente una vez. Reprocesamiento manual no implementado.
- Integrar capas territoriales oficiales y validación científica antes de cualquier uso operativo; las alertas externas no forman parte de este incremento.
- Administración del incremento 06 histórico: no incluía rate limiting, recuperación de contraseña, HTTPS ni gestión avanzada de sesiones. RC4 incorpora restablecimiento por administrador y revocación de sesiones; HTTPS, límites de acceso y recuperación autónoma por correo requieren configuración y validación antes de exposición pública.
- WebGIS: funcionamiento satelital reportado por el usuario; adjuntar evidencia final de compilación, revisar interacción, accesibilidad y proveedor de teselas para producción.
- 08/09: Jest, cobertura correspondiente, CI/CD, pruebas de atributos de calidad (incluida carga k6) y evidencias. No se atribuyen resultados de estas actividades al apartado 06.
- Actualizar las SDD con los resultados finales cuando se completen las integraciones. Los documentos de diseño del Sprint 1 se conservan como línea base; el ADR registra la sustitución de Leaflet.

## 10. Preparación para despliegue

El mismo repositorio PostgreSQL se utilizará en desarrollo y despliegue. Cambiar la conexión mediante `DATABASE_URL` y mantener las migraciones; el proveedor elegido debe soportar PostGIS. Para un servicio administrado, seguir sus requisitos de TLS (p. ej. `sslmode=require` o verificación de certificado según proveedor). No exponer el puerto PostgreSQL a Internet. Configurar un `JWT_SECRET` persistente y `CORS_ORIGINS` con el origen HTTPS real; compilar el frontend con `VITE_API_URL` apuntando al servicio HTTPS. El archivo Compose incluido es solo para desarrollo local; no es el despliegue definitivo. El servicio todavía no está listo para producción: quedan validación real, RabbitMQ, backups/restauración, pooling, control de acceso, observabilidad, caché y validación de calidad. No contiene migración de datos del prototipo local anterior; si ya registraste información que necesites preservar, conserva el respaldo y acuerda una importación específica antes de sustituirlo.

Referencias técnicas oficiales: [Docker PostGIS](https://github.com/postgis/docker-postgis), [índices espaciales](https://postgis.net/documentation/faq/spatial-indexes/) y [transacciones Psycopg](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).

## Vigencia en PRODUCT-RC4

Operar PRODUCT-RC4 con el manual incluido en la raíz de su paquete. El perfil independiente importa una instantánea opcional mediante el subcomando importar-anp y conserva correo deshabilitado durante la revisión.

[Matriz PRODUCT-RC4](../../MATRIZ-ACEPTACION-PRODUCT-RC4.md)
