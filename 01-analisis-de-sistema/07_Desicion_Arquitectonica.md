# Registro de Decisiones Arquitectónicas (ADRs)

Las decisiones del Sprint 1 guían la vigilancia preventiva de focos de calor y peligro meteorológico en Perú. La justificación conserva el planteamiento original. La última columna recoge su aplicación en el Sprint 2.

| ID | Decisión arquitectónica | Driver relacionado | Justificación | Aplicación en el Sprint 2 |
| :--- | :--- | :--- | :--- | :--- |
| **ADR-001** | Arquitectura Dirigida por Eventos (EDA) con Bus de Mensajes | DA01 - Latencia <br> DA02 - Event Broker <br> DA03 - Resiliencia | Se propone desacoplar la ingesta, procesamiento, persistencia y notificación mediante eventos. | RabbitMQ distribuye los eventos de focos a tres consumidores. En modo local se usa una cola en PostgreSQL. |
| **ADR-002** | Procesamiento de Observaciones en Flujo | DA01 - Latencia <br> DA03 - Resiliencia | Se propone procesar observaciones conforme estén disponibles, sin interpretar un punto de calor como incendio confirmado. | El consumidor Python publica una evaluación por observación y un aviso cuando lo indica la regla de la fuente. Las pruebas con datos sintéticos ejercitan la evaluación experimental. |
| **ADR-003** | Persistencia Geoespacial | DA05 - Base de Datos GIS | Se propone conservar observaciones y evaluaciones para consultas territoriales e históricas. | PostgreSQL con PostGIS almacena focos, evaluaciones y avisos. La API también guarda el estado de vigilancia y el producto meteorológico. |
| **ADR-004** | Clean Architecture e Integración por Adaptadores | DA04 - Alertas <br> DA06 - Mantenibilidad | Desacopla la lógica del cálculo de nivel de riesgo de los proveedores de notificaciones externas (Webhooks, SMS, Email) y tecnologías de base de datos. | Los adaptadores de SERFOR y NASA FIRMS alimentan la ingesta satelital. El adaptador de SENAMHI obtiene el FWI para la vigilancia. La composición conecta dominio, aplicación, adaptadores e infraestructura. |
