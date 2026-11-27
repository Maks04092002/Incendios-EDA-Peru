# Drivers Arquitectónicos

| ID | Driver Arquitectónico | Origen | ¿Por qué influye en la arquitectura? |
| :--- | :--- | :--- | :--- |
| **DA01** | Reducción medible de latencia interna en el procesamiento y las notificaciones. | AC01 – Rendimiento | Favorece consumidores de eventos; no elimina el polling periódico de la fuente. |
| **DA02** | Desacoplamiento entre fuentes satelitales y consumidores. | RC01 – Event Broker | Obliga a usar un Message Broker con garantías de entrega (*at-least-once*) ; el particionamiento regional queda por evaluar. |
| **DA03** | Ingesta masiva e ininterrumpida de fuentes heterogéneas. | AC03 – Fiabilidad; AC04 – Disponibilidad y recuperación | Impone el uso de microservicios de ingesta asíncrona con búferes de tolerancia a fallos ante cortes de red. |
| **DA04** | Difusión automatizada y multicanal de alertas de peligro. | RF08 – Notificaciones | Requiere la creación de servicios consumidores dedicados a enviar notificaciones (Webhooks, SMS, Email) de forma asíncrona. |
| **DA05** | Almacenamiento optimizado de series de tiempo y datos GIS. | RC03 – Base de Datos | Condiciona el modelo de datos a bases de datos relacionales con soporte geoespacial (PostGIS); TimescaleDB queda por evaluar. |
| **DA06** | Mantenibilidad y evolución modular del sistema. | AC06 – Mantenibilidad | Exige la separación de responsabilidades en capas (Clean Architecture) para modificar o actualizar componentes sin afectar innecesariamente otros módulos. |