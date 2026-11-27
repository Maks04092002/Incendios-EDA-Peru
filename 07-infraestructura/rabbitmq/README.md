# RabbitMQ — EDA distribuida

El adaptador y el worker del apartado 06 se reutilizan (`app/infraestructura/broker.py`, `app/worker.py`). Exchange topic durable `incendios.eventos`. Exchange fanout y cola de errores `incendios.fallidos`.

| Evento | Productor | Colas |
|---|---|---|
| PuntoCalorDetectado | M1 | incendios.persistencia, incendios.procesamiento |
| EvaluacionRiesgoCalculada | M3 | incendios.persistencia |
| AlertaGenerada | M3 | incendios.persistencia, incendios.alertas |

El productor solicita confirmación del broker y publicación mandatory. Los consumidores confirman tras completar el handler; hacen hasta tres intentos y rechazan sin reencolar si se agotan, enviando a dead letter. Los efectos de persistencia usan claves idempotentes. No hay garantía exactamente una vez, transacción distribuida ni reconexión automática del worker ante caída de broker. Reiniciar manualmente un worker detenido; evaluar recuperación en 09. La alerta es simulada y no se comunica con brigadistas reales.

## Evidencia local

Desde 07-infraestructura:

```powershell
docker compose --env-file .env.local -f compose.servicios.yml exec rabbitmq rabbitmq-diagnostics -q ping
docker compose --env-file .env.local -f compose.servicios.yml exec rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers
```

Abrir http://127.0.0.1:15673 con usuario `incendios` y la contraseña RABBITMQ_PASSWORD del archivo local, sin compartirla. Con los consumidores activos observar Exchanges/Queues. Para una evidencia de entrega, detener temporalmente solo el worker `persistencia` de este proyecto, realizar ingesta demo y verificar mensajes pendientes en esa cola. Reiniciarlo y comprobar drenaje y persistencia. No purgar colas ni eliminar volúmenes. Verificar que los datos repetidos conservan el total de IDs únicos. Una cola vacía por sí sola no prueba éxito: comprobar dead letters y base de datos.

Referencia: https://www.rabbitmq.com/docs/management
