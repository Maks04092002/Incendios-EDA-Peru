# C3 — Componentes del consumidor de procesamiento

Esta vista amplía el proceso `python -m app.worker procesamiento` del diagrama C2. Su entrada es un evento `PuntoCalorDetectado`. El resultado es una evaluación y, cuando la regla de la fuente lo indica, un aviso.

```mermaid
flowchart TB
    MQ[("RabbitMQ")]
    DB[("PostgreSQL")]
    subgraph Worker["Consumidor de procesamiento · Python"]
        Entrada["Recepción y validación<br/>RabbitMQPublisher.consumir<br/>Evento.desde_dict"]
        Evaluador["Reglas por fuente<br/>EvaluadorRiesgoService"]
        Estrategia["EstrategiaExperimental<br/>Evaluación de datos de prueba"]
        Config["PostgresRepository<br/>Lectura de configuración"]
        Salida["Publicación de eventos<br/>RabbitMQPublisher.publicar"]
    end

    MQ -->|Cola incendios.procesamiento| Entrada
    Entrada -->|Entrega evento validado| Evaluador
    Evaluador -->|Consulta alertas_demo| Config
    Config -->|Lee configuración| DB
    Evaluador -->|Evalúa datos de prueba| Estrategia
    Evaluador -->|Evaluación y aviso si procede| Salida
    Salida -->|Publica en incendios.eventos| MQ
```

| Fuente de la observación | Resultado del procesamiento |
| --- | --- |
| SERFOR | Registra una evaluación `NO_EVALUADO` y solicita publicar un aviso `REVISAR` en el panel. |
| NASA FIRMS | Registra `NO_EVALUADO`. Genera un aviso de panel para confianza nominal (`n`) o alta (`h`). |
| Datos de prueba (`FIXTURE_DEMO`) | La estrategia asigna un nivel experimental cuando reconoce la confianza. El nivel alto activa el aviso simulado si `alertas_demo` está habilitado. |

El consumidor de persistencia guarda los eventos publicados. SENAMHI tiene su propio recorrido de vigilancia, descrito en la [vista dinámica](Vista-Dinamica-Secuencia.md).

[Casos de uso](../06-implementacion/backend/app/aplicacion/casos_uso.py) · [Adaptadores del broker](../06-implementacion/backend/app/infraestructura/broker.py) · [Diagrama de código](Nivel4-DiagramadeCodigo.md)
