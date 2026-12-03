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

Endpoint y volumen equivalentes: `GET /api/puntos-calor?limite=100&offset=0`, cuatro registros, una primera solicitud más 30 muestras por modo, sin consultas automáticas del frontend. La primera se informa por separado y no integra los percentiles.

| Métrica | Sin caché | Con caché | Reducción |
| --- | ---: | ---: | ---: |
| Solicitudes | 30 | 30 | — |
| Registros por respuesta | 4 | 4 | — |
| Media | 123.395 ms | 80.624 ms | 34.66% |
| p50 | 123.092 ms | 79.482 ms | 35.43% |
| p95 | 159.511 ms | 112.767 ms | 29.30% |
| p99 | 167.806 ms | 115.683 ms | — |
| Máximo | 167.806 ms | 115.683 ms | — |

En modo cacheado se verificaron `cache_configurada=true`, `redis_ping=true`, una clave vigente al finalizar y TTL restante de 13 s. El campo histórico `cache_hit_confirmado` expresa esa comprobación de clave y TTL; no mide cuántas peticiones fueron servidas desde Redis. El comportamiento de hit se comprobó por separado mediante pruebas del adaptador. En modo sin caché se verificó `cache_configurada=false`; `redis_ping=false` indica que no se realizó PING en ese modo. La primera respuesta cacheada fue 245.524 ms frente a 146.659 ms sin caché; se informa separadamente de los percentiles de las 30 muestras.

## Evidencia histórica preservada

El usuario entregó previamente una ejecución sin Redis: 30 consultas, cuatro registros, primera consulta 196.537 ms, media 70.977 ms, p50 67.760 ms y p95 97.682 ms. Es evidencia histórica válida, pero no se usa para calcular la reducción anterior porque no comparte necesariamente el mismo entorno y momento de ejecución.

## Reproducción

```powershell
# Desde 07, cargue las variables privadas en la consola del medidor.
. ./scripts/entorno.ps1
# Inicie la API con caché en otra terminal: ./scripts/iniciar.ps1 -Rol api
python redis/medir.py --modo con-cache --n 30 --json evidencias/redis-con-cache-fecha.json --csv evidencias/redis-con-cache-fecha.csv
# Reiniciar la API con ./scripts/iniciar.ps1 -Rol api -SinCache antes de medir sin Redis.
python redis/medir.py --modo sin-cache --n 30 --json evidencias/redis-sin-cache-fecha.json --csv evidencias/redis-sin-cache-fecha.csv
python redis/comparar.py --sin-cache evidencias/redis-sin-cache-fecha.json --con-cache evidencias/redis-con-cache-fecha.json --salida evidencias/comparacion-redis-fecha.json
```

El script exige que el modo declarado coincida con la configuración observada de la API. Cargue URL, token y secretos mediante variables privadas; los archivos resultantes no deben contenerlos.

Referencia: [Redis cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/).
