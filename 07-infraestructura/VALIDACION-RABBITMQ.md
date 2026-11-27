# Validación RabbitMQ

## Topología implementada

| Recurso | Tipo/configuración | Uso |
| --- | --- | --- |
| `incendios.eventos` | Exchange `topic`, durable | Publica eventos EDA por su tipo. |
| `incendios.fallidos` | Exchange `fanout`, durable | Recibe mensajes que agotaron reintentos. |
| `incendios.persistencia` | Cola durable, DLX `incendios.fallidos` | Consume detección, evaluación y alerta para persistencia. |
| `incendios.procesamiento` | Cola durable, DLX `incendios.fallidos` | Consume detecciones y calcula evaluación experimental. |
| `incendios.alertas` | Cola durable, DLX `incendios.fallidos` | Consume alertas y registra notificación simulada. |
| `incendios.fallidos` | Cola durable | Retiene mensajes dead-letter. |

El publicador utiliza mensajes persistentes, `mandatory=True`, `message_id`, `correlation_id` y confirmaciones de publicación. Los consumidores usan `prefetch_count=1`, realizan ACK únicamente al finalizar el handler y reintentan hasta tres veces con pausas de 0.25 s y 0.50 s. Tras el tercer fallo, hacen `basic_nack(..., requeue=False)` para activar el dead-letter exchange. Los errores de conexión recuperables vuelven a conectar después de cinco segundos; errores de autenticación o permisos se propagan.

## Ejecución integral real

**Entorno:** FastAPI temporal con `BROKER_MODE=rabbitmq`, tres procesos worker y esquema aislado `codex_validation_20261127`.

| Comprobación | Resultado observado |
| --- | --- |
| Contenedor RabbitMQ | Saludable. |
| Conectividad AMQP | API y los tres workers conectados. |
| Consumidores | Uno activo en cada una de las colas `persistencia`, `procesamiento` y `alertas`. |
| Ingesta de prueba | Cuatro publicaciones aceptadas y un registro inválido rechazado. |
| Reingesta | La misma ingesta no duplicó registros de negocio. |
| Persistencia final | 4 detecciones, 4 evaluaciones, 1 alerta y 1 notificación simulada. |
| Colas después del procesamiento | 0 mensajes listos y 0 no reconocidos en cada cola. |
| Cola de fallidos | 0 mensajes. |

El cierre de colas prueba que los mensajes del recorrido correcto fueron entregados y reconocidos. La prueba de integración Jest contra esa instancia temporal también aprobó contratos, autenticación, autorización, ingesta repetida, lectura, exportación y filtros.

## Fallos, reintentos y DLQ

`app/tests/test_broker_rabbit.py` verificó sin depender de un broker externo:

1. declaración de exchanges, colas y seis bindings;
2. reconexión después de un fallo transitorio de AMQP;
3. ACK solo tras completar el handler;
4. tres intentos fallidos y posterior NACK sin reencolar.

En la ejecución real no se inyectó deliberadamente un fallo de handler ni se dejó un mensaje en DLQ, para no contaminar el esquema temporal con datos fallidos. Por ello se informa DLQ vacío, no una recuperación real de un mensaje fallido. Una prueba futura puede publicar un fixture controlado que fuerce un error y verificar su entrada a `incendios.fallidos` en un entorno descartable.

## Idempotencia

La identidad determinista de observaciones y las restricciones de PostgreSQL impidieron duplicados tras una segunda ingesta. La métrica se verificó en el esquema temporal, nunca contra los datos de aplicación.

## Reproducción

1. Inicie servicios siguiendo [DESPLIEGUE.md](DESPLIEGUE.md).
2. Configure `BROKER_MODE=rabbitmq`, `RABBITMQ_URL` y un `DB_SCHEMA` temporal.
3. Inicie API y los tres workers descritos en la guía.
4. Ejecute una ingesta demo autenticada y consulte Management UI o la API de estado.
5. Revise conteos SQL en el esquema temporal y las colas antes de eliminar dicho esquema.

Referencias: [publisher confirms](https://www.rabbitmq.com/docs/publishers), [reliability](https://www.rabbitmq.com/docs/reliability) y [dead-letter exchanges](https://www.rabbitmq.com/docs/dlx).
