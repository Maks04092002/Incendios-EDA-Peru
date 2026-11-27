# Resiliencia

Las pruebas existentes cubren reintentos de consumidor, NACK hacia DLQ, reconexión transitoria de RabbitMQ y fallback de lectura cuando Redis falla. Falta una prueba de incidente completo con reinicio controlado y medición temporal; por eso no se declara recuperación integral.
