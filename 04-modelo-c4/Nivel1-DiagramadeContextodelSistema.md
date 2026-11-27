# C1 — Diagrama de Contexto del Sistema

Vista de contexto: solo muestra personas, el sistema de monitoreo y sistemas
externos. RabbitMQ, bases de datos y clases pertenecen a niveles posteriores.

```mermaid
flowchart LR
    COEN["Analista COEN"]
    SERFOR["Gestor SERFOR"]
    INDECI["Analista INDECI"]
    Brigada["Brigadista local"]
    Admin["Administrador del sistema"]
    Sistema["Sistema de monitoreo de puntos de calor y evaluación experimental de riesgo"]
    FIRMS["NASA FIRMS"]
    Datos["Responsable de datos"]
    Canal["Servicios externos de notificación"]

    COEN -->|Consulta monitoreo| Sistema
    SERFOR -->|Consulta contexto territorial| Sistema
    INDECI -->|Consulta y exporta información| Sistema
    Sistema -->|Notificaciones experimentales| Brigada
    Sistema -->|Solicita entrega| Canal
    Datos -->|Consulta históricos| Sistema
    Admin -->|Administra acceso y configuración| Sistema
    FIRMS -->|Proporciona observaciones satelitales| Sistema
```

El sistema trabaja con observaciones satelitales y evaluaciones
experimentales. No confirma incendios por sí mismo.
