# Restricciones del Sistema

| ID | Restricción | Descripción |
| :--- | :--- | :--- |
| **RC01** | **Paradigma Orientado a Eventos** | El sistema usa arquitectura orientada a eventos (EDA) para los focos satelitales. En modo distribuido emplea RabbitMQ y en modo local usa una cola en PostgreSQL. |
| **RC02** | **Procesamiento de Flujos (Stream Processing)** | Los consumidores Python procesan y registran los eventos de los focos satelitales. Flink o Spark Streaming quedan como alternativas por evaluar con el docente. |
| **RC03** | **Almacenamiento Geoespacial y Temporal** | La persistencia de capas vectoriales y series temporales debe usar PostgreSQL con PostGIS. TimescaleDB queda como opción por evaluar. |
| **RC04** | **Integración con Fuentes Externas Abiertas** | SERFOR y NASA FIRMS aportan focos de calor en Perú. NASA FIRMS requiere una clave en el servidor. SENAMHI aporta un producto meteorológico fechado. Copernicus Sentinel y GOES-16 figuran como candidatos del diseño inicial. |
| **RC05** | **Actualización de alertas y consultas** | El WebGIS consulta la API REST para refrescar focos, avisos, peligro meteorológico y estado de las fuentes. WebSockets figura como alternativa del diseño inicial. |

La [vista de contenedores](../04-modelo-c4/Nivel2-DiagramadeContenedores.md) describe los servicios y sus dependencias.
