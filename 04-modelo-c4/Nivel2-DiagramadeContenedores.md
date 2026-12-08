# C2 — Contenedores

El WebGIS se ejecuta en el navegador. Una API FastAPI atiende las consultas, autentica a los usuarios y programa la vigilancia. En el modo distribuido, tres procesos Python consumen los eventos de RabbitMQ.

```mermaid
flowchart TB
    Focos["SERFOR y NASA FIRMS<br/>Fuentes de focos de calor"]
    Meteo["SENAMHI<br/>Peligro meteorológico"]
    Bases["NASA GIBS y OpenStreetMap<br/>Mapas base"]
    subgraph Sistema["Incendios EDA Perú · modo RabbitMQ"]
        Web["WebGIS · React y MapLibre GL JS"]
        API["API y vigilancia automática · FastAPI"]
        MQ[("RabbitMQ<br/>incendios.eventos")]
        Proc["Procesamiento · Python"]
        Persist["Persistencia · Python"]
        Alertas["Alertas · Python"]
        DB[("PostgreSQL con PostGIS")]
        Cache[("Redis · caché opcional")]
    end

    Web -->|REST · consultas y administración| API
    Web -->|Descarga teselas| Bases
    API -->|Consulta focos por HTTPS| Focos
    API -->|Obtiene el índice por WFS| Meteo
    API -->|AMQP · observaciones| MQ
    API -->|SQL · consultas y escrituras| DB
    API -->|Caché de listados de focos| Cache
    MQ -->|Observaciones| Proc
    Proc -->|Publica evaluaciones y avisos| MQ
    Proc -->|Configuración de prueba| DB
    MQ -->|Observaciones, evaluaciones y avisos| Persist
    Persist -->|Guarda eventos| DB
    MQ -->|Alertas generadas| Alertas
    Alertas -->|Registra entregas simuladas| DB
```

La vigilancia consulta SERFOR cada 15 minutos, NASA FIRMS cada 30 minutos cuando hay una clave configurada y SENAMHI cada hora. Si una consulta falla, programa otro intento a los cinco minutos; si SENAMHI aún no publica un producto vigente, espera la siguiente consulta programada. La API guarda el estado de las consultas y el producto meteorológico en PostgreSQL. El panel recibe el producto mientras está vigente.

La instalación local RC4 utiliza RabbitMQ y tres consumidores. El backend también admite un modo local con `BrokerLocal`. Para el despliegue previsto, Cloudflare Pages alojará el WebGIS; la API, los consumidores, PostgreSQL/PostGIS, RabbitMQ y Redis requieren un servidor permanente. La API se publicará mediante HTTPS, por ejemplo con Cloudflare Tunnel. Esta arquitectura es una preparación y aún no tiene una URL pública verificada. Consulte la [guía de despliegue](../operacion/DESPLIEGUE-CLOUDFLARE.md).

## Relación con los seis módulos

| Módulo | Contenedores que lo implementan |
| --- | --- |
| M1 · Gestión de datos satelitales | La vigilancia de FastAPI obtiene observaciones y las publica en el broker. |
| M2 · Gestión de puntos de calor | El consumidor de persistencia registra los puntos en PostgreSQL/PostGIS. |
| M3 · Evaluación experimental del riesgo | El consumidor de procesamiento aplica las reglas de la fuente y publica el resultado. |
| M4 · Monitoreo geoespacial | WebGIS y FastAPI consultan focos, evaluaciones y peligro meteorológico. Redis acelera los listados de focos cuando está configurado. |
| M5 · Gestión de alertas | Procesamiento genera los avisos, persistencia los guarda y WebGIS los presenta. El consumidor de alertas atiende el canal simulado. |
| M6 · Administración del sistema | La API controla el acceso por rol, gestiona usuarios y configuración y registra la auditoría en PostgreSQL. |

[Composición del backend](../06-implementacion/backend/app/infraestructura/composicion.py) · [Vigilancia automática](../06-implementacion/backend/app/infraestructura/vigilancia.py) · [Entrada de los consumidores](../06-implementacion/backend/app/worker.py)
