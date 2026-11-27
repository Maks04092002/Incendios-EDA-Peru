# Contratos EDA — versión 1

Se conservan exactamente los tres tipos de eventos del Sprint 1. El campo `id` es determinista por tipo e identidad del resultado. `correlacion_id` es el ID del punto de calor. `ocurrido_en` es la fecha de emisión, no la fecha de adquisición. El esquema JSON describe el sobre y campos mínimos; la validación de correlación y reglas de dominio se realiza en `Evento.desde_dict`.

| Evento | Productor | Consumidores |
|---|---|---|
| PuntoCalorDetectado | M1 | M2, M3 |
| EvaluacionRiesgoCalculada | M3 | M2 |
| AlertaGenerada | M3 | M2, M5 |

Los tres ejemplos son sintéticos, generados a partir del código. No son detecciones reales. En RabbitMQ cada consumidor dispone de su cola durable; en modo local se simulan suscripciones con registros independientes en PostgreSQL. Una publicación aceptada no equivale a entrega ni a procesamiento. No se garantiza exactamente una entrega; se diseñan consumidores idempotentes. El estado de notificación se registra aparte, por ID de alerta, para tolerar el orden de llegada. El procesamiento con RabbitMQ todavía debe validarse en 07; debe estabilizarse la versión/configuración de la regla ante reentregas.
