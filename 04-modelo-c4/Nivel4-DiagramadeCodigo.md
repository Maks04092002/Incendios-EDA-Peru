# C4 — Código del evaluador de riesgo

`EvaluadorRiesgoService` es el manejador del consumidor de procesamiento. Recibe la estrategia, el publicador y el acceso a la configuración al construir el sistema. En Python, estos tres contratos se declaran mediante `Protocol`.

```mermaid
classDiagram
    class EvaluadorRiesgoService {
        +ejecutar(evento)
        -_registrar_revision(evento, version, advertencia, solicitar)
    }
    class Evento {
        +str tipo
        +str correlacion_id
        +dict datos
        +crear(tipo, correlacion, datos)
        +desde_dict(raw)
    }
    class IEstrategiaEvaluacionRiesgo {
        <<interface>>
        +evaluar(punto, alertas_demo)
    }
    class IEventPublisher {
        <<interface>>
        +publicar(evento)
    }
    class IConfiguracion {
        <<interface>>
        +configuracion()
    }
    class EstrategiaExperimental {
        +evaluar(punto, alertas_demo)
    }
    class RabbitMQPublisher {
        +publicar(evento)
    }
    class BrokerLocal {
        +publicar(evento)
    }
    class PostgresRepository {
        +configuracion()
    }

    EvaluadorRiesgoService ..> Evento : consume y crea
    EvaluadorRiesgoService --> IEstrategiaEvaluacionRiesgo : evalúa datos de prueba
    EvaluadorRiesgoService --> IEventPublisher : publica resultados
    EvaluadorRiesgoService --> IConfiguracion : lee alertas_demo
    IEstrategiaEvaluacionRiesgo <|.. EstrategiaExperimental
    IEventPublisher <|.. RabbitMQPublisher
    IEventPublisher <|.. BrokerLocal
    IConfiguracion <|.. PostgresRepository
```

Para SERFOR y NASA FIRMS, `ejecutar` llama a `_registrar_revision`. La evaluación conserva el identificador del punto como `correlacion_id`. Si procede un aviso, el evento de alerta conserva esa misma correlación y referencia la evaluación mediante `evaluacion_id`.

[Evaluador](../06-implementacion/backend/app/aplicacion/casos_uso.py) · [Puertos de aplicación](../06-implementacion/backend/app/aplicacion/puertos.py) · [Estrategia de dominio](../06-implementacion/backend/app/dominio/estrategias.py) · [Modelo de eventos](../06-implementacion/backend/app/dominio/modelos.py)
