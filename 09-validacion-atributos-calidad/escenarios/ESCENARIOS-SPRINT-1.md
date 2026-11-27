# Escenarios operativos trazados al Sprint 1

Los umbrales ausentes se mantienen como “pendiente de línea base”; no se introducen objetivos nuevos como requisitos del curso.

| ID | Fuente / estímulo | Ambiente / artefacto | Respuesta esperada | Medida original | Procedimiento reproducible |
| --- | --- | --- | --- | --- | --- |
| EC-REN-01 | 1,000 observaciones simuladas | RabbitMQ y un consumidor local | Consumir, validar, evaluar y confirmar | p95 recepción-confirmación; línea base pendiente | Publicar fixtures aislados, correlacionar timestamps de broker/worker y guardar CSV. k6 solo mide REST, no sustituye esta prueba. |
| EC-ESC-01 | Misma carga con 1, 2 y N consumidores | Broker, consumidores, PostgreSQL | Aumentar capacidad sin pérdida ni cola sostenida | throughput, cola, CPU y memoria | Ejecutar `k6/escalabilidad.js` por nivel y repetir una carga EDA fija con 1/2/N workers; capturar management API y recursos. |
| EC-FIA-01 | Reinicio de consumidor y duplicados | Consumer y repositorio | Reintentar, confirmar tras procesar e impedir duplicados | éxito, duplicados, recuperados, recuperación | En esquema temporal, detener un worker propio, reenviar un ID, reiniciarlo y contar persistencias, ACK/NACK y DLQ. |
| EC-DIS-01 | Interrupción controlada de API o consumer | API/servicio de procesamiento aislado | Recuperar y conservar estado permitido | disponibilidad, MTTR; RTO/RPO pendientes | Registrar t0 del fallo y t1 de salud/restauración. No detener PostgreSQL ni servicios ajenos. |
| EC-SEG-01 | Credenciales, roles e inputs válidos/inválidos | FastAPI y administración | Autorizar solo acciones permitidas | autorizaciones correctas y rutas sensibles expuestas | Ejecutar suites REST/Pytest, registrar 401/403/422 y revisar que no haya secretos en archivos versionados. |
| EC-MAN-01 | Cambio controlado de adaptador | Dominio/adaptadores | Mantener reglas y limitar pruebas afectadas | cobertura, complejidad, dependencias, tests afectados | Reemplazar solo un adaptador en una rama/entorno de pruebas y ejecutar ambas suites; aún pendiente. |
| EC-INT-01 | CSV/JSON válidos e inválidos | Fuente, contratos y eventos | Normalizar válidos y rechazar inválidos trazablemente | válidos, contratos conformes, errores | Ejecutar fixtures NASA/mock, esquema de eventos y contrato OpenAPI; conservar errores sin claves. |
| EC-USA-01 | Usuarios de prueba consultan, filtran y leen alerta | WebGIS | Completar tareas sin ambigüedad crítica | tareas, tiempo, errores, cuestionario | Aplicar guion de tres tareas y formulario anónimo; aún pendiente. |

## Secuencia para carga REST

1. Iniciar API, PostgreSQL, Redis y RabbitMQ de pruebas con sus health checks.
2. Verificar que RabbitMQ no tiene mensajes previos en las colas de prueba y que la API responde `/api/health`.
3. Ejecutar `smoke.js` a 1 VU. Revisar errores y guardar `--summary-export`.
4. Ejecutar `escalabilidad.js` con 10, 50, 100, 200, 500, 1000 y 2000 VUs sólo mientras el entorno mantenga los límites definidos por la ejecución y no se acumulen colas.
5. Para cada nivel, capturar: solicitudes, RPS, p50/p90/p95/p99, máximo, errores, checks, CPU/memoria, conexiones PostgreSQL y profundidad de colas.
6. Marcar el primer nivel que no se pudo realizar o que presentó saturación; no sustituirlo por una estimación.
