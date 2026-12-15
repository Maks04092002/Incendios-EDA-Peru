# Despliegue de Incendios EDA Perú

El frontend está publicado en [Cloudflare Pages](https://incendios-eda-peru.pages.dev/). El 15/12/2026 devolvió HTTP 200, pero la dirección temporal de la API configurada en esa compilación ya no resolvía. Para recuperar el acceso público, primero se necesita una API disponible por HTTPS. La ruta prevista es [Azure para Estudiantes y Cloudflare Pages](DESPLIEGUE-AZURE.md).

## Arquitectura de destino

```mermaid
flowchart LR
  U[Usuario] --> P[Cloudflare Pages: React y MapLibre]
  P -->|HTTPS| A[Subdominio de API y Caddy]
  A --> V[Servidor permanente: FastAPI y consumidores]
  V --> D[(PostgreSQL / PostGIS)]
  V --> Q[(RabbitMQ)]
  V --> R[(Redis)]
```

Cloudflare Pages sirve el frontend estático. La API de este proyecto depende de PostgreSQL/PostGIS, RabbitMQ, Redis y procesos de fondo para ingesta y evaluación; por ello necesita un servidor persistente. Un túnel instalado en la PC dejaría de funcionar cuando esta se apague. Los Python Workers admiten FastAPI, pero no ejecutan este backend tal cual: sus consumidores de RabbitMQ y dependencias de sistema requieren una adaptación adicional. [Pages con Git](https://developers.cloudflare.com/pages/get-started/git-integration/), [Python Workers](https://developers.cloudflare.com/workers/languages/python/packages/fastapi/), [limitaciones del runtime](https://developers.cloudflare.com/workers/languages/python/stdlib/), [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectivity-options/).

## 1. Servidor de API

Preparar primero un servidor permanente para FastAPI, tres consumidores, PostgreSQL/PostGIS, RabbitMQ y Redis. Las credenciales y direcciones siguientes se configuran como secretos en el servidor, nunca en el frontend ni en Git:

| Variable | Uso |
|---|---|
| `APP_PROFILE=operacional`, `BROKER_MODE=rabbitmq`, `DB_AUTO_MIGRATE=0` | Perfil y procesamiento que se utilizarán en la API y los consumidores. |
| `DATABASE_URL`, `DB_SCHEMA` | Conexión de ejecución a PostgreSQL/PostGIS y esquema de la aplicación. |
| `MIGRATION_DATABASE_URL` | Conexión con permisos de migración, usada solo durante la preparación y actualización de la base. |
| `RABBITMQ_URL`, `RABBITMQ_CONSUMER_URL`, `RABBITMQ_HEALTH_URL` | Conexiones para publicar, consumir y comprobar el estado de RabbitMQ. Los consumidores necesitan su propia URL configurada. |
| `RABBITMQ_PROVISION_URL` | Conexión con permisos para crear la topología AMQP, usada solo durante su aprovisionamiento. |
| `REDIS_URL` | Conexión privada a Redis. |
| `JWT_KEYS`, `JWT_ACTIVE_KID` | Claves JWT estables y clave activa. `JWT_KEYS` es un objeto JSON como `{"principal":"VALOR_ALEATORIO_PRIVADO"}`; `JWT_ACTIVE_KID` debe ser `principal`. Cada valor debe contener al menos 32 bytes y generarse de forma aleatoria. `JWT_SECRET` por sí solo no configura el perfil operacional. |
| `ADMIN_PASSWORD` | Contraseña de 12 a 128 caracteres para crear el administrador inicial; solo se necesita durante el bootstrap. |
| `NASA_FIRMS_MAP_KEY` | Clave privada de NASA FIRMS para habilitar esa fuente. |
| `CORS_ORIGINS` | Origen HTTPS exacto de Pages y, si existe, dominio propio; varios orígenes se separan con comas. |
| `VIGILANCIA_AUTOMATICA=1` | Habilita las consultas programadas a las fuentes. |

Con las dependencias del backend instaladas y las variables de preparación configuradas, ejecutar desde `06-implementacion/backend`:

```bash
python -m app.operacion migrar --bootstrap-admin
python -m app.operacion provisionar-rabbitmq
```

Las migraciones requieren una base preparada con PostGIS y permisos apropiados. Ejecutar el bootstrap del administrador en una instalación nueva y configurar las identidades de ejecución con los permisos necesarios; no dejar credenciales de migración ni de aprovisionamiento en los servicios de ejecución. Después iniciar la API y un consumidor por cada rol `persistencia`, `procesamiento` y `alertas`, supervisados para que reinicien si fallan. El relay y la vigilancia se ejecutan dentro de la API con sus valores predeterminados. Configurar respaldos y recuperación de PostgreSQL. No exponer PostgreSQL, RabbitMQ ni Redis a Internet.

Azure permite asignar un nombre DNS a la IP pública de la VM y publicar la API por HTTPS con Caddy. Si el proyecto cuenta con un dominio administrado en Cloudflare, también puede usar un túnel con nombre mediante [cloudflared-api.example.yml](cloudflared-api.example.yml), ejecutado como servicio en la VM. La autenticación JWT permanece activa en ambos casos.

## 2. Cloudflare Pages

Conectar el repositorio Git a **Workers & Pages → Create → Pages → Import an existing Git repository**. Configurar:

| Campo | Valor |
|---|---|
| Rama de producción | Rama publicada y revisada del proyecto |
| Directorio raíz | `06-implementacion/frontend` |
| Comando de compilación | `npm ci && npm run build:cloudflare` |
| Directorio de salida | `dist` |
| Variable de compilación | `VITE_API_URL=https://api.example.invalid` como plantilla; sustituir por el origen HTTPS real, sin barra final |

Configurar `VITE_API_URL` también en los despliegues de vista previa, o desactivar esas compilaciones. El comando `build:cloudflare` falla si falta la URL o si apunta a HTTP, localhost o un dominio de ejemplo. El valor es público en el JavaScript compilado; **nunca** colocar allí claves de NASA FIRMS, contraseñas, JWT ni cadenas de base de datos. `VITE_METEO_PUBLICO` solo se habilita en loopback en la versión actual y permanecerá desactivado en Pages. MapTiler es opcional y requiere clave y origen autorizados; si se usa un dominio personalizado, `VITE_MAPTILER_ORIGIN` debe coincidir con ese origen. Vite copia `public/_headers` a `dist/_headers` para las respuestas estáticas. [Configuración de Pages](https://developers.cloudflare.com/pages/configuration/build-configuration/), [encabezados de Pages](https://developers.cloudflare.com/pages/configuration/headers/).

## 3. Verificación antes de la publicación

1. Confirmar `https://api.example.invalid/api/live` y `/api/ready` con HTTP 200 **después de sustituir el dominio de ejemplo**.
2. Abrir la URL HTTPS de Pages y comprobar que el login llama a la API pública, no a `127.0.0.1`.
3. Probar mapa, estado de SERFOR/NASA FIRMS/SENAMHI, filtros y descarga del CSV.
4. Reiniciar el servidor y comprobar que la ingesta automática vuelve a funcionar sin la PC.
5. Guardar el enlace público, proveedor, configuración y evidencia de integración para la entrega del producto.

Para mostrar Swagger en la sustentación, usar el entorno local de la demostración. El despliegue público queda pendiente de una VM operativa con HTTPS y de validar el recorrido desde Pages.
