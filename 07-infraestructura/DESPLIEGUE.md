# Despliegue local de infraestructura

Esta guía prepara el entorno local de Sprint 2. No publica servicios en Internet.

## Requisitos

- Docker Desktop con Docker Compose.
- Python y el entorno virtual del backend.
- Node.js y npm para el WebGIS.
- Un archivo `.env.local` privado, creado desde las plantillas; nunca se versiona.

## 1. Preparar secretos locales

Desde `07-infraestructura`, ejecutar:

```powershell
./scripts/preparar.ps1
```

El script solicita la contraseña actual de PostgreSQL, crea `.env.local` con la URL y genera secretos locales para RabbitMQ, Redis y JWT. Si el archivo ya existe, lo conserva. No copie ese archivo a Git ni a evidencias. Para cambiar su contenido, consulte primero las consecuencias de modificar credenciales en servicios existentes.

## 2. Iniciar los servicios

PostgreSQL/PostGIS mantiene su Compose del apartado 06:

```powershell
Set-Location C:\Incendios-EDA-Peru\06-implementacion
$pg = Read-Host 'Contraseña PostgreSQL local' -AsSecureString
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', $pg).Password
docker compose -f compose.postgis.yml up -d
```

RabbitMQ y Redis se levantan desde infraestructura:

```powershell
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
docker compose --env-file .env.local -f compose.servicios.yml up -d
docker compose --env-file .env.local -f compose.servicios.yml ps
```

Puertos locales esperados: PostgreSQL `5434`, RabbitMQ AMQP `5673`, RabbitMQ Management `15673` y Redis `6380`. Todos se enlazan a `127.0.0.1`.

## 3. Configurar y arrancar la API

En otra consola, ejecute el iniciador con el rol `api`: este carga `.env.local`, configura RabbitMQ y Redis y arranca FastAPI. En un esquema nuevo, la primera ejecución también necesita una contraseña inicial para el administrador (12 a 128 caracteres). El backend migra el esquema configurado por `DB_SCHEMA` cuando `DB_AUTO_MIGRATE=1`.

```powershell
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
$admin = Read-Host 'Contraseña inicial admin si el esquema es nuevo' -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $admin).Password
./scripts/iniciar.ps1 -Rol api
```

Compruebe `http://127.0.0.1:8001/api/health` y `http://127.0.0.1:8001/docs`. El campo `cache_configurada` indica que la API recibió `REDIS_URL`; no sustituye un PING autenticado.

Swagger pertenece al proceso FastAPI. Para reconocerlo, compruebe que `/docs` y `/openapi.json` respondan correctamente y que `/api/health` indique `almacenamiento: postgresql-postgis`. Si otro proceso ocupa `8001`, consulte el puerto donde arrancó `uvicorn`. En Windows puede identificar al propietario con estos comandos. Un servidor de vista previa del WebGIS puede responder en `/api/health` sin ofrecer Swagger.

```powershell
$procesoApi = (Get-NetTCPConnection -LocalPort 8001 -State Listen).OwningProcess
Get-CimInstance Win32_Process -Filter "ProcessId=$procesoApi" | Select-Object Name,CommandLine
```

La URL `127.0.0.1` solo funciona en el equipo que ejecuta la API. La docente podrá abrir la documentación REST desde otro equipo cuando el servicio se publique con una URL accesible en el despliegue.

## 4. Ejecutar consumidores RabbitMQ

Tras iniciar la API y crear el administrador, abra tres consolas y ejecute un comando por consola. Cada iniciador carga las variables de `.env.local`:

```powershell
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
./scripts/iniciar.ps1 -Rol persistencia
# En otra consola: ./scripts/iniciar.ps1 -Rol procesamiento
# En otra consola: ./scripts/iniciar.ps1 -Rol alertas
```

En `http://127.0.0.1:15673` se deben observar las colas `incendios.persistencia`, `incendios.procesamiento` e `incendios.alertas` con consumidores activos. La UI requiere las credenciales locales de RabbitMQ.

## 5. Verificación segura

```powershell
# Desde la carpeta 07: Redis utiliza la variable local sin imprimirla.
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
docker compose --env-file .env.local -f compose.servicios.yml exec redis sh -lc 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping'

# PostgreSQL: el script es exclusivamente de lectura.
Get-Content postgresql/analisis.sql | docker exec -i 06-implementacion-postgres-1 psql -U incendios -d incendios
```

Para las pruebas de integración, defina `TEST_DATABASE_URL` y `TEST_REDIS_URL` contra recursos locales. Pytest crea y elimina sus propios esquemas `test_*`; el recorrido EDA documentado usó un esquema temporal específico. No apunte pruebas destructivas a datos de aplicación.

La caché de consultas puede devolver un resultado anterior o parcial hasta que expire su TTL (15 segundos por defecto), por ejemplo si se consulta mientras la ingesta sigue procesándose. Espere ese intervalo para observar todos los puntos recién persistidos.

## 6. Detener el entorno

Detenga primero API y consumidores con `Ctrl+C`. Solo cuando sea necesario detener servicios de este proyecto:

```powershell
docker compose --env-file .env.local -f compose.servicios.yml stop
```

No elimine volúmenes ni bases existentes desde esta guía.

## Preparación del Sprint 3 en Oracle Cloud

Antes de habilitar una URL pública, seleccione la arquitectura de la VM y compruebe que todas las imágenes y dependencias funcionen en ella. La imagen `postgis/postgis:16-3.7` del Compose actual se publica para `linux/amd64`; una VM Ampere A1 requiere PostGIS compatible con ARM64. Prepare la configuración privada de la API, el arranque persistente de la API y sus tres consumidores, el proxy HTTPS y el almacenamiento de PostgreSQL. Finalmente verifique desde otra red `/api/health`, `/docs`, el acceso autenticado, un flujo completo de foco a aviso y la lectura de SENAMHI. Documente la URL y los componentes utilizados para la presentación. [Plataformas de la imagen PostGIS](https://hub.docker.com/v2/repositories/postgis/postgis/tags/16-3.7)
