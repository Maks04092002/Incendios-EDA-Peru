# 07. Infraestructura — Sprint 2

Incremento de infraestructura para Incendios EDA Perú. Se conserva PostgreSQL 16 + PostGIS 3.7 del apartado 06, el frontend MapLibre y la API REST existente. Se agrega RabbitMQ real y Redis como caché opcional. Esta entrega es de desarrollo local, no un despliegue público.

## 1. Arquitectura y configuración

| Servicio | Dirección local | Finalidad |
|---|---|---|
| PostgreSQL/PostGIS existente | 127.0.0.1:5434 | Persistencia definitiva |
| RabbitMQ | 127.0.0.1:5673 | AMQP |
| RabbitMQ Management | http://127.0.0.1:15673 | Inspección de colas |
| Redis | 127.0.0.1:6380 | Caché de lectura |
| FastAPI | http://127.0.0.1:8001/docs | API y Swagger |
| React | http://127.0.0.1:5173 | WebGIS |

Los puertos externos distintos de los predeterminados reducen conflictos con otros proyectos. Docker Compose mantiene un proyecto separado `incendios-infra07`; no crea ni elimina una nueva base de datos. RabbitMQ dispone de volumen; Redis es desechable, limitado a 64 MB. Todas las publicaciones de puertos se restringen a localhost. Las etiquetas de las imágenes son de familia de versión: fijar versiones/digests comprobados antes de desplegar.

```mermaid
flowchart LR
    UI[React + MapLibre] --> API[FastAPI REST]
    FIRMS[NASA FIRMS / demo] --> API
    API --> EX[RabbitMQ: incendios.eventos]
    EX --> Q1[Cola persistencia]
    EX --> Q2[Cola procesamiento]
    EX --> Q3[Cola alertas]
    Q1 --> W1[Consumidor M2]
    Q2 --> W2[Consumidor M3]
    Q3 --> W3[Consumidor M5]
    W1 --> PG[(PostgreSQL/PostGIS)]
    W2 --> PG
    W2 --> EX
    W3 --> PG
    API --> REDIS[(Redis: cache-aside)]
    API --> PG
```

## 2. Incorporación al repositorio

Copiar las carpetas `07-infraestructura` y `06-implementacion` incluidas en el ZIP sobre la raíz del proyecto, aceptando los reemplazos de archivos puntuales. No eliminar las carpetas existentes. El parche 06 solo agrega `cache_redis.py`, `test_cache_redis.py`, `requirements-infra.txt` y reemplaza `composicion.py`. No toca frontend, esquema SQL, Docker de PostgreSQL ni datos.

## 3. Arranque local en PowerShell

1. Mantener PostgreSQL en ejecución y detener la API anterior con Ctrl+C. No detener otros contenedores. Antes de cambiar de modo, comprobar `/api/ingesta/estado`: no deben quedar entregas PENDIENTE en el broker local; revisar FALLIDO si existe. Los mensajes locales no se migran automáticamente a RabbitMQ. La base y sus datos se conservan.
2. Desde la raíz:

```powershell
cd C:\Incendios-EDA-Peru\07-infraestructura
Get-NetTCPConnection -LocalPort 5673,15673,6380 -ErrorAction SilentlyContinue
```

Si alguno está ocupado, elegir un puerto libre y modificar las variables correspondientes en `.env.local` después de crearlo. No modificar los puertos internos ni exponer servicios a Internet.

```powershell
.\scripts\preparar.ps1
docker compose --env-file .env.local -f compose.servicios.yml up -d
docker compose --env-file .env.local -f compose.servicios.yml ps
```

`preparar.ps1` solicita la contraseña actual de PostgreSQL sin mostrarla y genera credenciales nuevas para RabbitMQ, Redis y JWT. Mantiene las credenciales si ya existe el archivo. `.env.local` contiene secretos en texto local: no compartir ni registrar en Git. Restringir acceso al archivo y a Docker. Se usa la misma contraseña de administrador de la aplicación ya creada en 06; no la de PostgreSQL. Reiniciar JWT invalida sesiones anteriores.

3. Instalar dependencias adicionales:

```powershell
cd ..\06-implementacion\backend
.\.venv\Scripts\python.exe -m pip install -r requirements-infra.txt
cd ..\..
```

4. En cuatro terminales distintas, desde la raíz, ejecutar un comando por terminal. Arrancar primero los tres consumidores, después la API.

```powershell
.\07-infraestructura\scripts\iniciar.ps1 -Rol persistencia
```
```powershell
.\07-infraestructura\scripts\iniciar.ps1 -Rol procesamiento
```
```powershell
.\07-infraestructura\scripts\iniciar.ps1 -Rol alertas
```
```powershell
.\07-infraestructura\scripts\iniciar.ps1 -Rol api
```

Si PowerShell bloquea scripts, revisar el mensaje y la política de ejecución del equipo; no desactivar políticas de seguridad globales. Si la base aún no tiene administrador, configurar `ADMIN_PASSWORD` antes de iniciar cada proceso. Para detener los procesos usar Ctrl+C. No cerrar PostgreSQL ni el frontend durante la validación.

5. Abrir Swagger en http://127.0.0.1:8001/docs, volver a autenticar, ejecutar Health y una ingesta demo. El frontend sigue en el puerto 5173; iniciar sesión de nuevo. La respuesta 202 confirma publicación, no persistencia; comprobar las colas y la base. Health solo verifica PostgreSQL/PostGIS; no verifica RabbitMQ ni Redis.

## 4. Validación

- [RabbitMQ: topología y evidencias](rabbitmq/README.md)
- [PostgreSQL: análisis e índices](postgresql/README.md)
- [Redis: estrategia y medición](redis/README.md)
- [NASA FIRMS y despliegue](DESPLIEGUE.md)

## 5. Estado

Se prepararon servicios y adaptador de caché. Se verificó sintaxis Python y se ejecutaron pruebas aisladas de caché con dobles de prueba. Docker, PostgreSQL, RabbitMQ y Redis reales deben verificarse en el equipo del estudiante. No se declara un resultado de latencia, disponibilidad o cobertura sin medirlo. No se ha modificado GitHub.
