# C4 — Nivel de Código

## Diseño propuesto: componente `ProcesarPuntoCalorUseCase`

Este nivel representa clases e interfaces de un componente concreto. Los
tipos son diseño propuesto: no existen todavía en el código real del
repositorio.

```mermaid
classDiagram
    class ConsumidorEventos {
        +recibir(evento)
    }
    class ProcesarPuntoCalorUseCase {
        +ejecutar(evento)
    }
    class ValidadorPuntoCalor {
        +validar(evento) ResultadoValidacion
    }
    class EvaluadorRiesgoService {
        +evaluarRiesgo(punto, contexto) NivelRiesgoExperimental
    }
    class IEstrategiaEvaluacionRiesgo {
        <<interface>>
        +evaluar(punto, contexto) NivelRiesgoExperimental
    }
    class IContextoTerritorial {
        <<interface>>
        +consultar(coordenada) ContextoTerritorial
    }
    class IEventPublisher {
        <<interface>>
        +publicar(evento)
    }
    class EstrategiaBasica {
        +evaluar(punto, contexto) NivelRiesgoExperimental
    }

    ConsumidorEventos --> ProcesarPuntoCalorUseCase
    ProcesarPuntoCalorUseCase --> ValidadorPuntoCalor
    ProcesarPuntoCalorUseCase --> EvaluadorRiesgoService
    ProcesarPuntoCalorUseCase --> IContextoTerritorial
    ProcesarPuntoCalorUseCase --> IEventPublisher
    EvaluadorRiesgoService --> IEstrategiaEvaluacionRiesgo
    IEstrategiaEvaluacionRiesgo <|.. EstrategiaBasica
```

Las reglas de `EstrategiaBasica` deben validarse experimentalmente. No se
define aquí un umbral térmico como confirmación de incendio.
