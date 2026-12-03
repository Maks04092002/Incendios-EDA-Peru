# Resultados de infraestructura

**Fecha de ejecución:** 27 de noviembre de 2026
**Entorno:** Windows local, Docker Desktop, red de loopback.
**Alcance:** validación técnica del Sprint 2; no producción.

## Resumen ejecutivo

| Validación | Estado | Evidencia |
| --- | --- | --- |
| PostgreSQL 16 + PostGIS 3.7 | Comprobada | `postgresql/analisis.sql`, `evidencias/postgresql-2026-11-27.json` |
| Redis autenticado y cache-aside | Comprobada | `evidencias/redis-*.json` |
| RabbitMQ EDA extremo a extremo | Comprobada | `evidencias/rabbitmq-2026-11-27.json` |
| Reintentos, ACK y DLQ de RabbitMQ | Comprobada por prueba automatizada; sin mensaje fallido real inyectado | `app/tests/test_broker_rabbit.py` |
| NASA FIRMS externo | Pendiente de clave autorizada | `app/tests/test_firms_adapter.py` |

## Servicios observados

| Servicio | Imagen/configuración | Estado observado |
| --- | --- | --- |
| PostgreSQL/PostGIS | `postgis/postgis:16-3.7`, `5434` | Contenedor saludable; extensiones y esquema consultables. |
| RabbitMQ | `rabbitmq:4-management`, `5673`/`15673` | Contenedor saludable; exchange y cuatro colas declarados. |
| Redis | `redis:7-alpine`, `6380`, `maxmemory 64mb`, `allkeys-lru` | Contenedor saludable; `PING` autenticado devolvió `PONG`. |

## Flujo EDA ejecutado

Se inició una API FastAPI temporal en el puerto local `8001`, con `BROKER_MODE=rabbitmq`, junto con tres consumidores: `persistencia`, `procesamiento` y `alertas`. Se usó el esquema aislado `codex_validation_20261127`.

1. La ingesta `demo` aceptó cuatro observaciones y rechazó una coordenada inválida.
2. Se repitió la misma ingesta para comprobar idempotencia.
3. RabbitMQ mostró un consumidor en cada cola de trabajo; al terminar no había mensajes listos ni sin confirmar, ni mensajes en la cola de fallidos.
4. PostgreSQL registró exactamente cuatro `PuntoCalorDetectado`, cuatro `EvaluacionRiesgoCalculada` y una `AlertaGenerada`; la notificación simulada fue una.

Esto valida publicación, entrega, procesamiento, reconocimiento y persistencia para el caso correcto. La cola de fallidos quedó vacía porque no se introdujo un fallo de negocio en el flujo real. La política de tres intentos y `basic_nack(..., requeue=False)` está cubierta por la prueba automatizada específica.

## Redis bajo condiciones equivalentes

El endpoint fue `GET /api/puntos-calor?limite=100&offset=0`, con cuatro registros, una consulta inicial y 30 muestras por modo, sin frontend activo. La medición verificó el modo efectivo por `/api/health`, y en el modo con caché verificó también `PING`, clave y TTL. La existencia de la clave no cuantifica los hits del servidor.

| Métrica | Sin caché | Con Redis | Cambio |
| --- | ---: | ---: | ---: |
| Media | 123.395 ms | 80.624 ms | -34.66% |
| p50 | 123.092 ms | 79.482 ms | -35.43% |
| p95 | 159.511 ms | 112.767 ms | -29.30% |
| Primera consulta | 146.659 ms | 245.524 ms | no comparable por inicialización |

La primera petición con Redis incluyó coste de calentamiento. En las 30 muestras posteriores el modo cacheado tuvo menor latencia. La evidencia histórica entregada por el usuario (`196.537 ms` primera consulta, media `70.977 ms`, p50 `67.760 ms`, p95 `97.682 ms`, sin Redis) se conserva como referencia histórica y no se mezcla con este experimento controlado.

## Hallazgos y acciones

- Se incorporó una validación explícita de `cache_configurada` en el endpoint de salud y en el medidor, para que `--modo` no pueda etiquetar falsamente un resultado.
- El adaptador NASA FIRMS limita la descarga a 10 MB, usa timeout de 25 s y reintenta errores de red o HTTP 429/5xx hasta tres intentos sin exponer la URL con clave.
- `analisis.sql` se mantuvo de solo lectura y evita imprimir coordenadas o IDs de observaciones innecesariamente.
- La base observada era pequeña. Para una conclusión de capacidad se requiere una carga sintética en esquema independiente y recursos monitorizados.

## Reproducción

Consulte [DESPLIEGUE.md](DESPLIEGUE.md). Los datos de cada medición pequeña se pueden recalcular con `redis/medir.py`, `redis/comparar.py` y `postgresql/analisis.sql` una vez configuradas las variables privadas locales.
