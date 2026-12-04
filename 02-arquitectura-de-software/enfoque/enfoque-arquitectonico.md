# Enfoque arquitectónico del sistema

## 1. Enfoque general

El sistema adopta la **arquitectura orientada a eventos (EDA)** para los focos de calor. SERFOR y NASA FIRMS alimentan la ingesta automática. Los consumidores de persistencia, procesamiento y alertas se comunican mediante el broker. El WebGIS consulta el estado disponible mediante la API REST.

La vigilancia meteorológica tiene su propio ciclo. FastAPI consulta SENAMHI, valida el día de vigencia y registra el producto FWI y el estado de la consulta en PostgreSQL. El navegador puede consultar ese estado incluso cuando el proveedor sigue publicando el boletín anterior.

## 2. Relación con los módulos funcionales

Los seis módulos del Sprint 1 cubren ingesta satelital, puntos de calor, evaluación experimental, monitoreo geoespacial, alertas y administración. La vigilancia de SERFOR y NASA FIRMS alimenta los módulos de ingesta y procesamiento. La capa de SENAMHI forma parte del monitoreo geoespacial. [Responsabilidades de los seis módulos](../componentes-arquitectonicos.md)

## 3. Decisiones de enfoque

| Decisión | Aplicación y justificación |
| --- | --- |
| EDA | Cada consumidor dispone de su propia suscripción en RabbitMQ. Persistencia y procesamiento pueden reaccionar al mismo foco de forma independiente. |
| API REST | El WebGIS usa FastAPI para autenticar al usuario y consultar datos y administración. El panel reúne focos y FWI sin esperar una descarga satelital en cada visita. |
| Clean Architecture y puertos | Las reglas de dominio y los casos de uso en Python se prueban independientemente de los adaptadores de proveedores, mensajería y persistencia. |
| Distribución | La API y los tres consumidores comparten código Python. Se ejecutan como procesos separados en modo RabbitMQ. El modo local utiliza una cola en PostgreSQL. |

## 4. Flujo de adquisición y consulta

```mermaid
flowchart TB
    SERFOR["SERFOR · ArcGIS REST"] --> T["Ingesta de focos"]
    FIRMS["NASA FIRMS · CSV"] --> T
    T -->|Observaciones| B[Broker]
    B -->|Focos| E[Evaluador]
    E -->|Evaluaciones y avisos| B
    B --> P[Persistencia]
    P --> D[(PostgreSQL con PostGIS)]
    S["SENAMHI · WFS"] --> V["Vigilancia · valida el FWI"]
    V -->|Producto y estado de consulta| D
    A[API REST] -->|Lee el estado disponible| D
    W["WebGIS · MapLibre"] --> A
```

## 5. Estado de implementación

Las tres integraciones se encuentran en el backend de `06-implementacion`. SERFOR se consulta cada 15 minutos, NASA FIRMS cada 30 minutos cuando hay clave y SENAMHI cada hora. La vigilancia reintenta a los cinco minutos tras un fallo. Estas frecuencias describen las consultas del sistema. La fecha de observación o vigencia proviene de cada proveedor. [Vigilancia automática](../../06-implementacion/backend/app/infraestructura/vigilancia.py) · [Evidencias del Sprint 2](../../ESTADO-SPRINT-2.md)
