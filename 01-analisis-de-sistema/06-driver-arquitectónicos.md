# Drivers Arquitectónicos

Los drivers del Sprint 1 orientan las decisiones. La última columna identifica su aplicación en el incremento actual y los objetivos que siguen abiertos.

| ID | Driver Arquitectónico | Origen | ¿Por qué influye en la arquitectura? |
| :--- | :--- | :--- | :--- |
| **DA01** | Reducción medible de latencia interna en el procesamiento y las notificaciones. | AC01 – Rendimiento | La vigilancia consulta periódicamente las fuentes. El broker desacopla la recepción de focos de su procesamiento. |
| **DA02** | Desacoplamiento entre fuentes satelitales y consumidores. | RC01 – Event Broker | RabbitMQ distribuye eventos por tipo a consumidores independientes. Los identificadores estables permiten procesar reentregas. |
| **DA03** | Ingesta masiva e ininterrumpida de fuentes heterogéneas. | AC03 – Fiabilidad; AC04 – Disponibilidad y recuperación | La vigilancia de FastAPI coordina consultas por fuente y reintentos. Los focos de SERFOR y NASA FIRMS entran al flujo de eventos. El producto de SENAMHI se guarda con su vigencia. |
| **DA04** | Difusión automatizada y multicanal de alertas de peligro. | RF08 – Notificaciones | El incremento publica avisos de revisión en el panel y admite un canal simulado para pruebas. La distribución por webhook, SMS o correo corresponde al objetivo multicanal del diseño inicial. |
| **DA05** | Almacenamiento optimizado de series de tiempo y datos GIS. | RC03 – Base de Datos | Condiciona el modelo de datos a bases de datos relacionales con soporte geoespacial (PostGIS); TimescaleDB queda por evaluar. |
| **DA06** | Mantenibilidad y evolución modular del sistema. | AC06 – Mantenibilidad | Exige la separación de responsabilidades en capas (Clean Architecture) para modificar o actualizar componentes sin afectar innecesariamente otros módulos. |
