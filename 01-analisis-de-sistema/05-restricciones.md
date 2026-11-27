# Restricciones del Sistema

| ID | Restricción | Descripción |
| :--- | :--- | :--- |
| **RC01** | **Paradigma Orientado a Eventos** | El sistema debe diseñarse e implementarse bajo la arquitectura orientada a eventos (EDA) utilizando RabbitMQ como broker previsto (Kafka es una alternativa no seleccionada). |
| **RC02** | **Procesamiento de Flujos (Stream Processing)** | El cálculo de algoritmos y correlación de riesgo se propone mediante consumidores Python. Flink o Spark Streaming quedan como alternativas por evaluar con el docente. |
| **RC03** | **Almacenamiento Geoespacial y Temporal** | La persistencia de capas vectoriales y series temporales debe usar PostgreSQL con PostGIS. TimescaleDB queda como opción por evaluar. |
| **RC04** | **Integración con Fuentes Externas Abiertas** | Se prioriza NASA FIRMS (VIIRS/MODIS). Copernicus Sentinel y GOES-16 quedan como fuentes candidatas, sujetas a confirmación del alcance. |
| **RC05** | **Actualización de alertas y consultas** | La capa de presentación (WebGIS) usará inicialmente consultas REST; WebSockets queda como alternativa de actualización por evaluar. |

Estas precisiones alinean el diseño inicial con el README y los ADR. Si alguna tecnología alternativa es una exigencia del docente, deberá confirmarse antes de modificar el alcance.
