# 07. Infraestructura

## Vigencia en PRODUCT-RC3 · 07/12/2026

El paquete probado usa PostgreSQL/PostGIS, RabbitMQ y Redis fijados por digest con puertos loopback. El esquema separado y los workers conservan el flujo académico. El C2 actual distingue relay, planificador, caché y perfiles. La tabla fechada siguiente conserva las versiones históricas.

[Estado del producto](../ESTADO-PRODUCTO.md) · [Guía de despliegue](../operacion/DESPLIEGUE-CLOUDFLARE.md) · [Contratos REST](../06-implementacion/openapi.json)

> El texto original que sigue conserva compromisos, fecha y referencias de su corte. Las afirmaciones de estado de ese corte se leen con la nota de vigencia anterior.

## Estado al 27 de noviembre de 2026

La infraestructura fue validada en un equipo local. No corresponde a un despliegue de producción ni a un servicio de respuesta a emergencias.

| Componente | Configuración local | Resultado de la validación |
| --- | --- | --- |
| PostgreSQL/PostGIS | `postgis/postgis:16-3.7`, puerto `5434` | Salud, esquema, índices y planes de consulta comprobados. |
| RabbitMQ | `rabbitmq:4-management`, AMQP `5673`, UI `15673` | Flujo FastAPI → broker → tres consumidores → PostgreSQL comprobado con un esquema temporal. |
| Redis | `redis:7-alpine`, puerto `6380`, contraseña requerida | PING autenticado, cache-aside, TTL y fallback comprobados. |
| NASA FIRMS | Adaptador HTTP/CSV | Validado con fixtures y mocks; consulta externa pendiente de una clave autorizada. |

Los resultados detallados están en:

- [Resultados generales](RESULTADOS-INFRAESTRUCTURA.md)
- [PostgreSQL y PostGIS](RESULTADOS-POSTGRESQL.md)
- [Redis](RESULTADOS-REDIS.md)
- [RabbitMQ](VALIDACION-RABBITMQ.md)
- [NASA FIRMS](INTEGRACION-NASA-FIRMS.md)
- [Guía local](DESPLIEGUE.md)

## Arquitectura validada

```text
FastAPI ──publica──> RabbitMQ (incendios.eventos)
                         ├─ incendios.persistencia ──> PostgreSQL/PostGIS
                         ├─ incendios.procesamiento ─> evaluación experimental
                         └─ incendios.alertas ───────> notificación simulada

FastAPI ──consulta──> Redis (cache-aside, TTL 15 s) ──> PostgreSQL/PostGIS
```

Los puntos de calor son observaciones o fixtures. Las evaluaciones y alertas del prototipo son experimentales; no son predicciones científicas validadas ni avisos operativos.

## Evidencias reproducibles

`evidencias/` contiene las muestras pequeñas que se conservan en Git:

- `redis-*-2026-11-27.json` y `.csv`: 30 solicitudes por modo, con y sin caché.
- `comparacion-redis-2026-11-27.json` y `.csv`: cálculo de reducción de latencia.
- `rabbitmq-2026-11-27.json`: instantánea del flujo EDA aislado.
- `postgresql-2026-11-27.json`: inventario y planes observados, sin coordenadas ni identificadores de observaciones.

No se guardan contraseñas, JWT, DSN con credenciales, ni claves NASA en esta carpeta.

## Límites

- La base principal tenía solo ocho eventos cuando se ejecutaron los planes; esos planes prueban el uso de índices, no una capacidad a gran escala.
- El flujo EDA se ejecutó en el esquema temporal `codex_validation_20261127`, separado de los datos de la aplicación.
- No se realizó una consulta real a NASA FIRMS porque no había una clave API autorizada.
- La administración de RabbitMQ y Redis se expone únicamente en `127.0.0.1` mediante los Compose locales.

## Referencias técnicas

- [RabbitMQ: confirmaciones de publicación](https://www.rabbitmq.com/docs/publishers)
- [RabbitMQ: fiabilidad y reconocimientos](https://www.rabbitmq.com/docs/reliability)
- [RabbitMQ: dead-letter exchanges](https://www.rabbitmq.com/docs/dlx)
- [Redis: patrón cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/)
- [PostgreSQL: uso de EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html)
- [PostGIS: ST_Intersects](https://postgis.net/docs/ST_Intersects.html)
