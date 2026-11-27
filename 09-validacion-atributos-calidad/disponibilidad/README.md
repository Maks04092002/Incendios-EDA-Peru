# Disponibilidad

`../k6/recovery.js` observa la salud y una lectura protegida de la API. Cualquier interrupción debe hacerse manualmente sobre una instancia aislada creada para la prueba. No detener PostgreSQL, RabbitMQ o Redis de otros proyectos. Guardar t0 del fallo, t1 de recuperación, solicitudes fallidas y las colas antes/después permite calcular MTTR y disponibilidad cuando se definan sus objetivos.
