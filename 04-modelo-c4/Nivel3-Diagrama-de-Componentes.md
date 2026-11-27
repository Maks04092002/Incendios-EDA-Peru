# C3 — Componentes del Servicio de Procesamiento

Diseño propuesto del servicio que consume observaciones y calcula una
evaluación experimental. No corresponde a clases existentes en el boilerplate
actual.

```mermaid
flowchart LR
    MQ[("RabbitMQ")]
    subgraph Servicio["Servicio de Procesamiento"]
        Consumer["Consumidor de eventos<br/>Adaptador de entrada"]
        UseCase["Caso de uso<br/>ProcesarPuntoCalorUseCase"]
        Validator["Validador<br/>Estructura y coordenadas"]
        Evaluator["EvaluadorRiesgoService<br/>Strategy de reglas"]
        ContextPort["IContextoTerritorial<br/>Puerto de lectura opcional"]
        PublisherPort["IEventPublisher<br/>Puerto de salida"]
        Context["Adaptador de consulta territorial"]
        Publisher["Adaptador Publisher RabbitMQ"]
    end
    DB[("PostgreSQL + PostGIS")]

    MQ -->|PuntoCalorDetectado| Consumer
    Consumer -->|DTO normalizado| UseCase
    UseCase --> Validator
    Validator --> Evaluator
    Evaluator -->|EvaluacionRiesgoCalculada| UseCase
    UseCase --> ContextPort
    Context -.implementa.-> ContextPort
    Context -->|SQL/PostGIS: solo lectura de contexto| DB
    UseCase --> PublisherPort
    Publisher -.implementa.-> PublisherPort
    Publisher -->|EvaluacionRiesgoCalculada / AlertaGenerada si corresponde| MQ
```

El caso de uso depende de interfaces. Las tecnologías solo aparecen en los
adaptadores.

El servicio de procesamiento no escribe observaciones ni resultados en PostGIS. Esa responsabilidad corresponde al consumidor de persistencia de C2.
