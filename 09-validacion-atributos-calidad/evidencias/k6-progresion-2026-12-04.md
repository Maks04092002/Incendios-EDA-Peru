# Prueba progresiva k6 del Sprint 2

El 4 de diciembre de 2026 se ejecutó el guion `load.js` contra una API FastAPI aislada en Windows, con un proceso, PostgreSQL/PostGIS y cuatro puntos ficticios. La prueba usó consultas protegidas de lectura, una pausa de un segundo entre iteraciones y escalones de 10 segundos. Durante la prueba se desactivaron la vigilancia automática y la caché.

| Usuarios virtuales | Solicitudes | Solicitudes/s | Errores HTTP | p50 global (ms) | p95 global (ms) | CPU máxima observada | RAM libre mínima observada |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 11 | 1.00 | 0% | 67.75 | 189.88 | 57% | 701 MiB |
| 10 | 94 | 8.40 | 0% | 69.07 | 697.19 | 76% | 716 MiB |

Ambos escalones cumplieron el umbral de error de `load.js`. **El máximo medido fue 10 usuarios virtuales concurrentes.** Antes de iniciar 50, la memoria libre bajó a 374 MiB y se detuvo la progresión. El guion admite 50, 100, 200, 500, 1.000 y 2.000 usuarios virtuales para otro entorno con recursos suficientes. Las cifras de CPU y memoria corresponden a muestras del host.

El presupuesto del generador de carga fue 1 CPU y 240 MiB de memoria en Docker. Las reglas de protección del ensayo exigían al menos 480 MiB de RAM libre para iniciar un escalón y un mínimo de 380 MiB durante la ejecución. Se configuró el corte antes del siguiente nivel para evitar presión de memoria sobre los servicios de la estación.

## Reproducción

Arranca la API en un esquema de pruebas, carga los fixtures y configura las credenciales demo mediante variables de entorno. Usa `SCENARIO_VUS` con 1 o 10 y registra `http_req_duration` y `http_req_failed` al finalizar cada escalón. Los archivos de salida agregados conservan las métricas de esta ejecución. [Guion de carga](../k6/load.js) · [Resultados agregados](k6-progresion-2026-12-04.json)
