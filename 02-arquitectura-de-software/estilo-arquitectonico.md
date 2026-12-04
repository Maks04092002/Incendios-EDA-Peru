# Estilo arquitectónico

## EDA como estilo principal

La ingesta de SERFOR y NASA FIRMS normaliza cada foco de calor. El broker lo distribuye a persistencia y procesamiento. Los eventos comparten el identificador del punto como correlación para reconstruir su recorrido.

| Evento | Contenido y destino |
| --- | --- |
| `PuntoCalorDetectado` | Observación satelital normalizada. La consumen persistencia y procesamiento. |
| `EvaluacionRiesgoCalculada` | Resultado de aplicar la regla de la fuente. Lo consume persistencia. Para focos reales conserva el estado `NO_EVALUADO`. |
| `AlertaGenerada` | Aviso con origen, canal y referencia a la evaluación. Lo reciben persistencia y alertas. Los avisos del canal `PANEL` quedan disponibles para consulta. |

## Flujo de eventos y consultas

```mermaid
flowchart TB
    FC["SERFOR y NASA FIRMS"] --> I["M1 · Ingesta satelital"]
    I -->|Foco normalizado| B[(RabbitMQ)]
    B -->|PuntoCalorDetectado| E["M3 · Procesamiento"]
    E -->|Evaluación y aviso si procede| B
    B -->|Eventos| P["M2 · Persistencia"]
    B -->|AlertaGenerada| N["M5 · Alertas"]
    P --> DB[(PostgreSQL con PostGIS)]
    N -->|Entrega simulada| DB
    S["SENAMHI"] -->|Producto FWI| V[Vigilancia]
    V -->|Guarda vigencia y última consulta| DB
    W["M4 · WebGIS"] -->|REST| API[FastAPI]
    A["M6 · Administración"] -->|REST| API
    API -->|Consultas y administración| DB
```

RabbitMQ confirma la publicación y cada consumidor confirma la entrega tras procesarla. Si su manejador falla tres veces, el consumidor rechaza la entrega y RabbitMQ la deriva a la cola de fallidos. Persistencia evita duplicados por tipo e identificador. El notificador simulado registra en la base las entregas de prueba. [Broker y suscripciones](../06-implementacion/backend/app/infraestructura/broker.py)

## Capas, principios y patrones

La [arquitectura lógica inicial](arquitectura-inicial.md) organiza presentación, aplicación y dominio, y acceso a datos. El código implementa puertos y adaptadores para que una variación del formato de un proveedor se resuelva en su adaptador.

| Principio o patrón | Ubicación en la implementación |
| --- | --- |
| Responsabilidad única e inversión de dependencias | `IngestaSatelitalUseCase` recibe `IFuenteSatelital` e `IEventPublisher`. El caso de uso normaliza y publica. Cada adaptador interpreta la respuesta del proveedor. |
| Adapter | `SerforAdapter` y `NASAFirmsAdapter` alimentan el mismo caso de uso. `SenamhiAdapter` recibe el producto meteorológico para `Vigilancia`. |
| Strategy | `EvaluadorRiesgoService` aplica las reglas de revisión por fuente. `EstrategiaExperimental` evalúa registros sintéticos de prueba. |
| Repository | `PostgresRepository` encapsula persistencia y consultas. `ConsultaConCache` puede decorar la lectura de focos con Redis. |
| Publish/Subscribe | En modo distribuido, cada consumidor se suscribe a los tipos de evento que procesa. En modo local, `BrokerLocal` registra las entregas en una cola SQL. |

La API y los consumidores usan la misma composición de dependencias. Los resultados de disponibilidad, rendimiento y recuperación se documentan para el entorno donde se midieron. [Puertos](../06-implementacion/backend/app/aplicacion/puertos.py) · [Composición](../06-implementacion/backend/app/infraestructura/composicion.py) · [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md)
