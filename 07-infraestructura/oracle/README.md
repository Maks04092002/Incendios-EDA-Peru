# Despliegue en Oracle Cloud Always Free

Estado: preparación para Sprint 3. Los pasos de esta guía se ejecutan en la VM Ubuntu 24.04 ARM64 cuando esté creada; todavía no constituyen una URL pública verificada.

## 1. Crear la instancia

En la **región principal** de la cuenta, crear una instancia `VM.Standard.A1.Flex` de **2 OCPU y 12 GB**, con imagen **Ubuntu 24.04 ARM64**, subred pública e IP pública. Guardar la clave SSH privada en el equipo local. En las reglas de ingreso de la VCN/NSG habilitar TCP 22 desde la IP de administración y TCP 80/443 desde Internet. No abrir PostgreSQL, RabbitMQ, Redis ni el puerto 8001. Si aparece falta de capacidad, probar otro dominio de disponibilidad o esperar. [Límites Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) · [Creación de instancias](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/launchinginstance.htm)

Oracle advierte que activar UFW en sus imágenes Ubuntu puede impedir el reinicio. Al obtener acceso, inspeccionar las reglas del sistema y permitir 80/443 conservando las reglas esenciales de Oracle. [Incidencia documentada por Oracle](https://docs.oracle.com/en-us/iaas/Content/Compute/known-issues.htm)

La conexión desde Windows usa `ssh -i "C:\ruta\clave.key" ubuntu@IP_PUBLICA`. No copiar el contenido de la clave privada al repositorio ni a un chat. [Acceso SSH a Ubuntu en OCI](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/connect-to-linux-instance.htm)

## 2. Preparar Ubuntu y el código

Los comandos siguientes se ejecutan en la VM. PostgreSQL/PostGIS se instala desde paquetes ARM64 de Ubuntu: la imagen `postgis/postgis:16-3.7` usada en el entorno local no se ejecuta de forma nativa en Ampere A1. [PostGIS ARM64](https://packages.ubuntu.com/noble/arm64/postgresql-16-postgis-3) · [Docker Compose ARM64](https://packages.ubuntu.com/noble/arm64/docker-compose-v2)

```bash
sudo apt update
sudo apt install -y software-properties-common
sudo add-apt-repository -y universe
sudo apt update
sudo apt install -y postgresql-16 postgresql-16-postgis-3 python3-venv docker.io docker-compose-v2 nginx nodejs npm git snapd
sudo systemctl enable --now postgresql docker nginx

sudo install -d -o ubuntu -g ubuntu /opt/incendios-eda-peru
git clone URL_DEL_REPOSITORIO /opt/incendios-eda-peru
cd /opt/incendios-eda-peru
```

Usar un commit revisado. Si el repositorio es privado, preparar acceso de lectura para la VM o transferir el código sin introducir un token en la línea de comandos.

## 3. Crear PostgreSQL y los secretos

En una base nueva, ejecutar una vez:

```bash
sudo -u postgres psql
```

Dentro de `psql`:

```sql
CREATE ROLE incendios LOGIN;
\password incendios
CREATE DATABASE incendios OWNER incendios;
\connect incendios
CREATE EXTENSION IF NOT EXISTS postgis;
\quit
```

La instrucción `\password` solicita la contraseña sin imprimirla en el historial. Elegir una contraseña hexadecimal para poder copiarla directamente a `DATABASE_URL`. Preparar los demás secretos con un gestor de contraseñas u `openssl rand -hex 32`.

```bash
sudo install -m 600 07-infraestructura/oracle/incendios.env.example /etc/incendios-eda.env
sudo nano /etc/incendios-eda.env
```

Reemplazar **todos** los valores `CAMBIAR_*`. Usar la misma contraseña RabbitMQ en `RABBITMQ_PASSWORD` y `RABBITMQ_URL`, y la misma contraseña Redis en `REDIS_PASSWORD` y `REDIS_URL`. La clave NASA FIRMS se guarda sólo aquí. `ADMIN_PASSWORD` es para crear la primera cuenta `admin`; `JWT_SECRET` debe ser estable entre reinicios. El archivo es privado y no se versiona.

## 4. Instalar backend y frontend

```bash
cd /opt/incendios-eda-peru/06-implementacion/backend
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-infra.txt

cd /opt/incendios-eda-peru/06-implementacion/frontend
npm ci
VITE_API_URL='' npm run build
sudo install -d /var/www/incendios
sudo cp -a dist/. /var/www/incendios/
```

El valor vacío de `VITE_API_URL` hace que el navegador consulte `/api/...` en el mismo origen. La API escucha sólo en `127.0.0.1:8001`; Nginx ofrece la interfaz y el proxy.

## 5. Iniciar broker, caché, API y consumidores

```bash
cd /opt/incendios-eda-peru
sudo docker compose --env-file /etc/incendios-eda.env -f 07-infraestructura/compose.servicios.yml up -d
sudo docker compose --env-file /etc/incendios-eda.env -f 07-infraestructura/compose.servicios.yml ps

sudo install -m 644 07-infraestructura/oracle/incendios-api.service /etc/systemd/system/
sudo install -m 644 07-infraestructura/oracle/incendios-worker@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now incendios-api.service
curl -fsS http://127.0.0.1:8001/api/health
sudo systemctl enable --now incendios-worker@persistencia.service incendios-worker@procesamiento.service incendios-worker@alertas.service
```

La primera ejecución usa `DB_AUTO_MIGRATE=1`. Una vez confirmada la respuesta saludable y creada la cuenta `admin`, editar `/etc/incendios-eda.env`: poner `DB_AUTO_MIGRATE=0` y eliminar `ADMIN_PASSWORD`. Después reiniciar los cuatro servicios. La contraseña del administrador queda almacenada como hash en PostgreSQL.

```bash
sudo systemctl restart incendios-api.service incendios-worker@persistencia.service incendios-worker@procesamiento.service incendios-worker@alertas.service
sudo systemctl --no-pager --full status incendios-api.service
```

## 6. Publicar Nginx y HTTPS

Primero comprobar la ruta HTTP:

```bash
cd /opt/incendios-eda-peru
sudo install -m 644 07-infraestructura/oracle/nginx-http.conf /etc/nginx/sites-available/incendios
sudo ln -sfn /etc/nginx/sites-available/incendios /etc/nginx/sites-enabled/incendios
sudo unlink /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
curl -fsS http://127.0.0.1/api/health
```

Con IP pública y puertos 80/443 accesibles, Certbot **5.4 o superior** puede emitir un certificado de IP de Let’s Encrypt. Su vigencia es de unos seis días y requiere renovación automática. El plugin Nginx aún no instala estos certificados, por eso se usa `webroot` y la plantilla HTTPS incluida. [Certificados de IP con Certbot](https://letsencrypt.org/2026/03/11/shorter-certs-certbot) · [Instalación oficial de Certbot](https://certbot.eff.org/instructions?os=snap&ws=nginx)

```bash
sudo snap install --classic certbot
sudo ln -s /snap/bin/certbot /usr/local/bin/certbot
certbot --version
PUBLIC_IP=REEMPLAZAR_POR_IP_PUBLICA
sudo certbot certonly --preferred-profile shortlived --webroot --webroot-path /var/www/incendios --ip-address "$PUBLIC_IP"

sudo install -d /etc/letsencrypt/renewal-hooks/deploy
sudo install -m 755 07-infraestructura/oracle/reload-nginx.sh /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
sed "s/REPLACE_PUBLIC_IP/$PUBLIC_IP/g" 07-infraestructura/oracle/nginx-https-ip.conf | sudo tee /etc/nginx/sites-available/incendios >/dev/null
sudo nginx -t
sudo systemctl reload nginx
sudo certbot renew --dry-run
```

Antes de emitir el certificado real, se puede repetir la orden `certonly` con `--staging`; el certificado de prueba no será confiable en el navegador. Verificar que el temporizador de renovación de Certbot esté activo. Si se usará un dominio, apuntar su DNS a la IP y emitir un certificado de dominio con Certbot; en ese caso adaptar `server_name` y rutas de certificado.

## 7. Verificación externa y operación

Desde otra red, abrir `https://IP_PUBLICA/`, `https://IP_PUBLICA/docs` y `https://IP_PUBLICA/api/health`. Entrar con `admin`, revisar el mapa y el estado de SERFOR, NASA FIRMS y SENAMHI. La vigilancia consulta automáticamente las fuentes cada 15 minutos, 30 minutos y una hora respectivamente; la disponibilidad de datos nuevos depende de lo publicado por cada fuente. `/api/health` verifica PostgreSQL/PostGIS, no garantiza que esas fuentes estén al día.

```bash
sudo systemctl status incendios-api.service 'incendios-worker@*.service'
sudo journalctl -u incendios-api.service -n 100 --no-pager
sudo docker compose --env-file /etc/incendios-eda.env -f 07-infraestructura/compose.servicios.yml ps
sudo certbot certificates
```

Documentar la URL pública, el commit desplegado y una captura del flujo completo para la demostración de Sprint 3. Conservar respaldos periódicos de PostgreSQL y una copia segura del archivo de configuración antes de actualizar el código.
