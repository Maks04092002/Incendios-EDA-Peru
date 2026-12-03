# Resultados reales disponibles

## Entorno y alcance

Las pruebas se realizaron el 27/11/2026 contra servicios locales autorizados: FastAPI, PostgreSQL 16.16 con PostGIS 3.7, Redis 7 y RabbitMQ 4. No representan un despliegue productivo ni garantizan alta disponibilidad.

## Lecturas REST con y sin Redis

Experimento controlado: una consulta inicial y 30 muestras al mismo endpoint `GET /api/puntos-calor?limite=100&offset=0`, cuatro registros por consulta, API sin frontend activo. El script verificó el modo configurado en `/api/health`; para el modo con caché comprobó PING, clave y TTL.

| Métrica | Sin caché | Con caché | Cambio |
| --- | ---: | ---: | ---: |
| Media | 123.395 ms | 80.624 ms | -34.66% |
| p50 | 123.092 ms | 79.482 ms | -35.43% |
| p95 | 159.511 ms | 112.767 ms | -29.30% |
| p99 | 167.806 ms | 115.683 ms | -31.06% |
| Primera consulta | 146.659 ms | 245.524 ms | calentamiento, no comparable aisladamente |

Redis respondió `PONG` y se observó una clave vigente con TTL restante de 13 segundos (configuración 15 s). Esa comprobación no cuantifica hits por petición. La lectura sin caché tuvo `cache_configurada=false`. Las muestras completas están en `07-infraestructura/evidencias/`.

La línea histórica aportada antes de este experimento es distinta y se conserva sin alterar: 30 consultas sin Redis, primera 196.537 ms, media 70.977 ms, p50 67.760 ms y p95 97.682 ms. No se usa para la comparación controlada porque las condiciones no son equivalentes.

## EDA, fiabilidad y persistencia

En un esquema temporal se publicó la ingesta demo dos veces a RabbitMQ con consumidores de persistencia, procesamiento y alertas activos. Las tres colas finalizaron con `ready=0`, `unacked=0` y DLQ vacía. PostgreSQL conservó una sola alerta, cuatro evaluaciones y cuatro puntos únicos: la segunda ingesta no produjo duplicados. La prueba confirma publicación, entrega, procesamiento, ACK y persistencia en ese entorno temporal.

No se simuló un reinicio de consumidor ni se midió tiempo de recuperación. El código y sus pruebas unitarias cubren reconexión transitoria, tres intentos y envío a DLQ tras fallo, pero ese comportamiento específico no se declara como una medición integral de recuperación.

## Pruebas automatizadas relacionadas

- Jest: el 27/11 aprobó 22 pruebas con 87.93% de sentencias sobre archivos que excluían el mapa. El 2/12, incluyendo `Mapa.jsx`, aprobó 18 pruebas y omitió 6 integraciones; cobertura: 79.1% sentencias, 77.69% ramas, 70.96% funciones y 81.88% líneas.
- Pytest: 37 aprobadas; Python 93.26% sentencias y 72.87% ramas (89% en total combinado reportado por coverage.py).

## k6 y máxima concurrencia

El smoke test local de k6 se ejecutó durante diez segundos con 1 VU y completó 38 solicitudes con 0 errores y 74 checks aprobados. El p95 global fue 182.49 ms; el p95 de `GET /api/puntos-calor` fue 101.02 ms. La ejecución valida el guion contra la API aislada, pero no mide el escenario original de 1,000 eventos EDA ni permite inferir escalabilidad.

No se ejecutaron niveles superiores, por lo que no hay comparación de RPS, percentiles, CPU/memoria, colas ni consumidores a 10–2,000 VUs. El máximo realmente probado es **1 VU**; los scripts dejan una progresión segura y reproducible hasta 2,000 VUs, con valor predeterminado de 1 o 10 según objetivo.
