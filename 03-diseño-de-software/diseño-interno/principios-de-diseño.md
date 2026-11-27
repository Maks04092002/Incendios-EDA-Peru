# Principios de Diseño SOLID en el Sistema de Monitoreo de Incendios

La aplicación de los principios **SOLID** en el diseño interno de los microservicios en Python/FastAPI busca favorecer mantenibilidad, extensibilidad y facilidad de prueba. Su cumplimiento deberá verificarse con código y pruebas.

---

## 1. SRP - Single Responsibility Principle (Principio de Responsabilidad Única)
Cada módulo y clase tiene una sola razón de cambio dentro de la arquitectura EDA:
* **`FIRMSIngestionService`:** Responsable exclusivamente de realizar el polling HTTP a la API de NASA FIRMS y obtener los datos crudos.
* **`EvaluadorRiesgoService`:** Encargado únicamente de evaluar experimentalmente los atributos disponibles (Bajo, Medio, Alto, Crítico), sin confirmar incendios.
* **`PuntoCalorPostGISRepository`:** Encargado en forma exclusiva de ejecutar las consultas de persistencia espacial (`ST_MakePoint`, `ST_Contains`) en PostGIS.
* **`RabbitMQEventPublisher`:** Encargado únicamente de formatear y serializar mensajes GeoJSON hacia las colas del bus de eventos.

---

## 2. OCP - Open/Closed Principle (Principio de Abierto/Cerrado)
Los módulos están abiertos a la extensión pero cerrados a la modificación:
* Mediante la interfaz `IEstrategiaEvaluacionRiesgo`, es posible incorporar nuevas reglas de clasificación de incendios (ejemplo: incorporar índices NDVI de Copernicus o datos de vientos de SENAMHI) creando una nueva clase sin modificar el motor principal de evaluación.

---

## 3. LSP - Liskov Substitution Principle (Principio de Sustitución de Liskov)
Las implementaciones concretas de proveedores de datos satelitales cumplen un contrato uniforme:
* Se propone que `NASAFirmsAdapter` y futuros adaptadores compatibles implementen la interfaz `IFuenteSatelital`. Cualquier componente consumidor puede tratar a cualquiera de ellas indistintamente mediante el método `obtenerAnomalias()`, si cumplen las precondiciones, poscondiciones y el comportamiento del contrato, permitiendo la sustitución sin alterar la lógica de la aplicación.

---

## 4. ISP - Interface Segregation Principle (Principio de Segregación de Interfaces)
Se definen contratos específicos y enfocados en lugar de interfaces monolíticas:
* **`INotificadorAlertas`:** Define únicamente el método `enviarAlerta(alerta: AlertaRiesgo)`.
* **`IAnomaliaReader`:** Define únicamente operaciones de lectura de coordenadas y temperaturas de brillo.
* Ningún componente está obligado a depender de métodos que no utiliza.

---

## 5. DIP - Dependency Inversion Principle (Principio de Inversión de Dependencias)
Los casos de uso del dominio dependen de abstracciones, no de detalles tecnológicos concretos:
* El caso de uso `ProcesarPuntoCalorUseCase` depende de las interfaces abstractas `IContextoTerritorial` e `IEventPublisher`, en lugar de acoplarse directamente a las librerías concretas `psycopg2` o `pika` (RabbitMQ). Esto permite realizar pruebas unitarias con repositorios *Mock* sin necesidad de levantar bases de datos reales.