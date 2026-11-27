# Integración satelital y preparación del despliegue

El apartado 06 incluye NASAFirmsAdapter para el CSV por país de NASA FIRMS (PER, VIIRS_NOAA20_NRT). Si se dispone de una MAP_KEY autorizada para el proyecto, configurar `NASA_FIRMS_MAP_KEY` en la terminal de la API antes de arrancarla. No incluir la clave en URL públicas, frontend, capturas ni Git. En Swagger, autenticarse y ejecutar POST /api/ingesta con `{"fuente":"nasa","dias":1}` (confirmar el enum en Swagger). Validar respuesta y consultar puntos filtrados por fuente NASA_FIRMS. Respetar cuotas y registrar hora de observación e ingesta. No se habilita un programador automático sin verificar la integración y sus límites. Una observación térmica no confirma un incendio. Los datos reales siguen NO_EVALUADO hasta disponer de reglas fundamentadas y validadas.

Referencia: https://firms.modaps.eosdis.nasa.gov/api/

## Paso futuro a producción

- Servicios PostgreSQL/PostGIS, RabbitMQ y Redis en red privada o administrados. No publicar puertos de administración ni usar credenciales de desarrollo.
- Configurar DATABASE_URL, RABBITMQ_URL, REDIS_URL y JWT_SECRET mediante secretos del proveedor; TLS, roles mínimos, rotación y copias de seguridad.
- Empaquetar API y workers por separado; agregar healthchecks de dependencias, supervisión y reconexión. Configurar CORS_ORIGINS y URL pública de API del frontend. Aplicar migraciones con cuenta autorizada.
- Usar HTTPS; restringir Swagger si procede. No trasladar las claves de NASA al navegador. Verificar atribución y condiciones de capas cartográficas.
- Ejecutar pruebas de integración reales, Jest y k6 antes de declarar aptitud para producción.

El Compose de este incremento está diseñado para el entorno local existente. No es un despliegue público completo ni una arquitectura de alta disponibilidad. Los contenedores de aplicación, la plataforma de alojamiento y su automatización quedan por concretar.
