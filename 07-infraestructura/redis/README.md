# Redis — estrategia cache-aside

Solo se cachean listados GET de puntos de calor (hasta 500 filas). Clave SHA-256 de tipo, filtros, límite, offset y espacio lógico de base/esquema. TTL inicial 15 segundos (configurable entre 1 y 60). Se conservan autenticación y autorización por solicitud; no se cachean tokens, usuarios, detalle, alertas, evaluaciones ni exportación. Cada respuesta cacheada puede quedar desactualizada hasta el TTL desde su generación; no hay invalidación por evento en este incremento. Ante fallo de Redis se consulta PostgreSQL. Límite de carga útil por entrada 512 KB, memoria 64 MB y política allkeys-lru. No es almacenamiento definitivo.

## Verificar servicio y uso

Desde 07-infraestructura:

```powershell
docker compose --env-file .env.local -f compose.servicios.yml exec redis sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping'
docker compose --env-file .env.local -f compose.servicios.yml exec redis sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli INFO stats'
```

Hacer varias consultas idénticas a GET /api/puntos-calor en menos de 15 segundos y repetir INFO stats; observar cambios en keyspace_hits y keyspace_misses. No ejecutar FLUSHALL. Los contadores son acumulados del servidor; controlar que el frontend no haga consultas durante la comparación.

## Medición comparativa

Detener solamente la API; mantener RabbitMQ, PostgreSQL y consumidores activos. Desde raíz arrancar la API sin caché:

```powershell
.\07-infraestructura\scripts\iniciar.ps1 -Rol api -SinCache
```

En otra terminal desde raíz:

```powershell
python .\07-infraestructura\redis\medir.py --modo sin-cache --n 30
```

Detener API y arrancarla normalmente (sin `-SinCache`). Repetir:

```powershell
python .\07-infraestructura\redis\medir.py --modo con-cache --n 30
```

La etiqueta de modo del script es declarada por quien ejecuta, no una verificación automática. El script pide contraseña del administrador en privado, obtiene token y mide primera consulta y 30 consultas secuenciales HTTP, con p50, p95 y media. Mantener datos, filtros y entorno iguales. Verificar hits/misses; repetir tres veces y conservar resultados sin inventarlos. No confundir esta medición inicial con k6 ni con una prueba de 2000 usuarios.

Para comprobar tolerancia a caída de caché, detener solo el servicio Redis de este Compose, solicitar GET de puntos y verificar que responde mediante PostgreSQL, luego volver a levantar Redis. No realizar esta prueba en producción.

Referencia: https://redis.io/docs/latest/develop/use-cases/cache-aside/redis-py/
