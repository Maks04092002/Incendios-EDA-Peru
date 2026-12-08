# Contratos EDA — versión 1

## Vigencia en PRODUCT-RC3 · 07/12/2026

Se conservan sobre, esquema y ejemplos EDA v1. La ruta real valida UTC/offset en `ocurrido_en`, mantiene ID derivado y correlación por punto, y admite reentrega. La topología RabbitMQ conserva tres suscripciones por rol. Los derivados salen mediante relay y la cola SQL registra estados locales.

[Trazabilidad definitiva](../../../MATRIZ-TRAZABILIDAD-DEFINITIVA.md) · [Actualización y evidencia](../../../INFORME-ACTUALIZACION-DOCUMENTAL.md) · [Manual de operación](../../../MANUAL-DE-USO-Y-OPERACION.md) · [Contratos REST y EDA](../../../referencia-backend/CATALOGO-ENDPOINTS-Y-CONTRATOS.md) · [Original de referencia](../../../historial/794e455-documentacion-original.zip)

> El texto original que sigue conserva compromisos, fecha y referencias de su corte. Las afirmaciones de estado de ese corte se leen con la nota de vigencia anterior.

Se conservan exactamente los tres tipos de eventos del Sprint 1. El campo `id` es determinista por tipo e identidad del resultado. `correlacion_id` es el ID del punto de calor. `ocurrido_en` es la fecha de emisión, no la fecha de adquisición. El esquema JSON describe el sobre y campos mínimos; la validación de correlación y reglas de dominio se realiza en `Evento.desde_dict`.

| Evento | Productor | Consumidores |
|---|---|---|
| PuntoCalorDetectado | M1 | M2, M3 |
| EvaluacionRiesgoCalculada | M3 | M2 |
| AlertaGenerada | M3 | M2, M5 |

Los tres ejemplos son sintéticos, generados a partir del código. No son detecciones reales. En RabbitMQ cada consumidor dispone de su cola durable; en modo local se simulan suscripciones con registros independientes en PostgreSQL. Una publicación aceptada no equivale a entrega ni a procesamiento. No se garantiza exactamente una entrega; se diseñan consumidores idempotentes. El estado de notificación se registra aparte, por ID de alerta, para tolerar el orden de llegada. El procesamiento con RabbitMQ todavía debe validarse en 07; debe estabilizarse la versión/configuración de la regla ante reentregas.

## Vigencia en PRODUCT-RC4

EDA v1 conserva los tres tipos de eventos. EvaluacionRiesgoCalculada agrega el objeto opcional contexto.anp en el campo de contexto existente. Correo es efecto del consumidor de SIMULADO y no añade tipos de evento ni cambia PANEL.

[Matriz PRODUCT-RC4](../../../MATRIZ-ACEPTACION-PRODUCT-RC4.md)
