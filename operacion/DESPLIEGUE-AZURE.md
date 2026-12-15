# Backend en Azure y frontend en Cloudflare Pages

La web pública usa [incendiosedaperu.dev](https://incendiosedaperu.dev/) y la API usa `https://incendios-eda-api.northcentralus.cloudapp.azure.com`. Caddy publica HTTPS y reenvía las solicitudes a FastAPI en el puerto local 8001. El backend se instaló desde el commit `f21d731`. [Disponibilidad de la API](https://incendios-eda-api.northcentralus.cloudapp.azure.com/api/ready)

## 1. Preparar la VM

1. Activar [Azure para Estudiantes](https://azure.microsoft.com/es-es/free/students/) y abrir [Suscripciones](https://portal.azure.com/#view/Microsoft_Azure_Billing/SubscriptionsBlade) para confirmar que la suscripción está activa. Revisar el crédito y mantener el límite de gasto.
2. En el portal, crear una **Máquina virtual** Linux con Ubuntu Server 24.04 LTS x64, autenticación por clave SSH y un disco persistente. Usar 2 vCPU y 4 GiB de RAM como punto de partida para la demo, por ejemplo `Standard_B2als_v2` si está disponible. Revisar el estimado total de VM, disco e IP antes de crearla. Este tamaño puede consumir crédito.
3. Mantener una IP pública estática. En la **Configuración** de esa IP, asignar la etiqueta DNS `incendios-eda-api` si está disponible y copiar el nombre completo que confirme Azure. Permitir entrada TCP 80 y 443 para HTTPS. Limitar TCP 22 a la IP desde la que se administra el servidor.
4. Conectarse por SSH e instalar [Docker Engine con Compose](https://docs.docker.com/engine/install/ubuntu/) y [Caddy](https://caddyserver.com/docs/install), ambos para Ubuntu. Usar la rama de entrega acordada del repositorio y registrar el commit que se instala. En un servidor nuevo, habilitar Docker y Caddy al arranque con `sudo systemctl enable --now docker caddy`.

[Creación de una VM Linux](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/quick-create-portal) · [Nombre DNS de Azure](https://learn.microsoft.com/en-us/azure/virtual-machines/create-fqdn) · [Tamaños de VM](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/basv2-series) · [Límite de gasto](https://learn.microsoft.com/en-us/azure/billing/billing-spending-limit)

## 2. Iniciar el backend

Desde la raíz del repositorio, crear el archivo privado de configuración con permisos restringidos.

```bash
umask 077
cp -n operacion/servidor/.env.example operacion/servidor/.env
chmod 600 operacion/servidor/.env
```

Completar los valores de la plantilla en la VM. Generar un valor independiente por secreto de infraestructura con `openssl rand -hex 32`, conservar una copia privada del material JWT y definir una clave inicial para el administrador. Para aceptar el dominio propio y el enlace de Pages, usar `CORS_ORIGINS=https://incendiosedaperu.dev,https://incendios-eda-peru.pages.dev`. Habilitar la vigilancia automática y configurar la clave NASA FIRMS en el servidor si está disponible. Si se importarán datos locales, planificar primero la restauración del respaldo en una base aislada y su validación.

```bash
dc() { sudo docker compose -f operacion/compose.servidor.yml --env-file operacion/servidor/.env "$@"; }
dc up -d --wait postgres rabbitmq redis
dc exec -T postgres sh /opt/incendios/preparar-roles.sh
dc run --build --rm --no-deps migrar
dc run --rm --no-deps provisionar-rabbitmq
dc exec -T rabbitmq sh /opt/incendios/preparar-roles.sh
dc up -d --wait api persistencia procesamiento alertas
curl --fail --silent --show-error http://127.0.0.1:8001/api/ready
```

## 3. Publicar HTTPS y conectar Pages

Configurar `/etc/caddy/Caddyfile` con el nombre DNS exacto de la VM y el puerto de loopback de la API.

```caddyfile
incendios-eda-api.<region>.cloudapp.azure.com {
    handle /api/* {
        header Cache-Control "no-store"
        reverse_proxy 127.0.0.1:8001
    }
    handle {
        respond 404
    }
}
```

Validar con `sudo caddy validate --config /etc/caddy/Caddyfile` y recargar con `sudo systemctl reload caddy`. Comprobar el certificado y HTTP 200 en `/api/live` y `/api/ready` desde fuera de la VM. Caddy solicita y renueva el certificado por el DNS público. [HTTPS en Caddy](https://caddyserver.com/docs/quick-starts/https)

En **Cloudflare → Workers & Pages → incendios-eda-peru → Settings**, actualizar lo siguiente para la publicación que se va a verificar.

| Campo | Valor |
| --- | --- |
| Directorio raíz | `06-implementacion/frontend` |
| Comando de compilación | `npm ci && npm run build:cloudflare` |
| Directorio de salida | `dist` |
| `VITE_API_URL` | `https://<nombre DNS completo de Azure>`, sin ruta ni barra final |

Usar la rama revisada para una vista previa. Añadir su origen HTTPS exacto a `CORS_ORIGINS` junto al origen principal, separados por comas, y recrear el contenedor `api`. Tras comprobar el recorrido, Pages permite elegir esa rama como rama de producción. Las variables de compilación surten efecto en la siguiente publicación. [Configuración de Pages](https://developers.cloudflare.com/pages/configuration/build-configuration/) · [Control de ramas](https://developers.cloudflare.com/pages/configuration/branch-build-controls/)

## 4. Registrar evidencia

- Comprobar inicio y cierre de sesión, mapa, estado de fuentes y exportación CSV desde Pages.
- Confirmar `/api/ready` y las tres colas con consumidores después de reiniciar la VM. Comprobar también que se conservan los datos.
- Registrar los dos subdominios, proveedor, commit y fecha en el informe. Para un dominio propio disponible, añadirlo desde **Custom domains** de Pages y autorizar ese nuevo origen en la API. [Dominios personalizados en Pages](https://developers.cloudflare.com/pages/configuration/custom-domains/)
