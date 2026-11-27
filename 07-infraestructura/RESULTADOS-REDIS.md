# Resultados Redis

## Configuración comprobada

| Propiedad | Valor local |
| --- | --- |
| Imagen | `redis:7-alpine` |
| Puerto | `127.0.0.1:6380` |
| Autenticación | `requirepass` configurado desde `.env.local` |
| Memoria máxima | 64 MB |
| Política de eliminación | `allkeys-lru` |
| TTL de consultas | 15 segundos |

La prueba autenticó `redis-cli` sin imprimir la contraseña y obtuvo `PONG`.

## Patrón aplicado

La API usa `ConsultaConCache`: intenta leer la clave determinista de la consulta, consulta PostgreSQL/PostGIS ante un miss y guarda el resultado con TTL. El namespace deriva de un hash del DSN y esquema, por lo que no expone el DSN ni mezcla esquemas de pruebas. Exportaciones y evaluaciones no se cachean. Las claves incluyen tipo, filtros, límite y offset; filtros o paginaciones distintas no comparten resultado.

No se cachean contraseñas, JWT ni listas administrativas. El endpoint `/api/health` informa `cache_configurada`, pero la medición también realizó un `PING` autenticado y comprobó una clave con TTL para demostrar la integración efectiva.

## Pruebas ejecutadas

| Caso | Resultado |
| --- | --- |
| Miss inicial y consulta al repositorio | Aprobado en Pytest y comprobación local. |
| Hit de la misma consulta | Aprobado; el repositorio se invocó una sola vez en el caso unitario. |
| TTL y expiración | Aprobado con TTL temporal de 2 s en prueba aislada y TTL restante de 13 s durante medición real. |
| Separación por filtros/paginación | Aprobado. |
| Fallback si Redis falla | Aprobado; la lectura vuelve a PostgreSQL/PostGIS. |
| Eliminación de clave temporal de prueba | Aprobado; la prueba elimina únicamente su clave UUID. |

La ejecución completa de backend del 27/11/2026 obtuvo **37 aprobadas** y no omitió el caso Redis real porque se proporcionó `TEST_REDIS_URL` local.

## Medición controlada

Endpoint y volumen equivalentes: `GET /api/puntos-calor?limite=100&offset=0`, cuatro registros, 30 solicitudes por modo, sin consultas automáticas del frontend.

| Métrica | Sin caché | Con caché | Reducción |
| --- | ---: | ---: | ---: |
| Solicitudes | 30 | 30 | — |
| Registros por respuesta | 4 | 4 | — |
| Media | 123.395 ms | 80.624 ms | 34.66% |
| p50 | 123.092 ms | 79.482 ms | 35.43% |
| p95 | 159.511 ms | 112.767 ms | 29.30% |
| p99 | 167.806 ms | 115.683 ms | — |
| Máximo | 167.806 ms | 115.683 ms | — |

En modo cacheado se verificaron `cache_configurada=true`, `redis_ping=true`, hit confirmado y TTL restante de 13 s. En modo sin caché se verificaron `cache_configurada=false` y `redis_ping=false`. La primera respuesta cacheada fue 245.524 ms frente a 146.659 ms sin caché, consistente con calentamiento y construcción de la conexión; por ello se informa separadamente de los percentiles de la muestra total.

## Evidencia histórica preservada

El usuario entregó previamente una ejecución sin Redis: 30 consultas, cuatro registros, primera consulta 196.537 ms, media 70.977 ms, p50 67.760 ms y p95 97.682 ms. Es evidencia histórica válida, pero no se usa para calcular la reducción anterior porque no comparte necesariamente el mismo entorno y momento de ejecución.

## Reproducción

```powershell
python redis/medir.py --modo con-cache --n 30 --salida evidencias/redis-con-cache-fecha
python redis/medir.py --modo sin-cache --n 30 --salida evidencias/redis-sin-cache-fecha
python redis/comparar.py --sin-cache evidencias/redis-sin-cache-fecha.json --con-cache evidencias/redis-con-cache-fecha.json --salida evidencias/comparacion-redis-fecha
```

El script exige que el modo declarado coincida con la configuración observada de la API. Cargue URL, token y secretos mediante variables privadas; los archivos resultantes no deben contenerlos.

Referencia: [Redis cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/).
