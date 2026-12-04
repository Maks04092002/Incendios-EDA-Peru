# C1 — Contexto del sistema

Incendios EDA Perú ayuda al analista a localizar focos de calor que requieren verificación en campo y a consultar las zonas de peligro meteorológico para el día en Perú.

```mermaid
flowchart LR
    Analista["Analista"]
    Admin["Administrador"]
    Sistema["Incendios EDA Perú<br/>Panel de vigilancia preventiva"]
    SERFOR["SERFOR<br/>Focos de calor"]
    FIRMS["NASA FIRMS<br/>Detecciones satelitales VIIRS"]
    SENAMHI["SENAMHI<br/>Índice meteorológico de incendios (FWI)"]
    Mapas["NASA GIBS y OpenStreetMap<br/>Cartografía base"]

    Analista -->|Consulta el mapa, revisa avisos y exporta focos| Sistema
    Admin -->|Supervisa el panel y gestiona usuarios y configuración| Sistema
    Sistema -->|Consulta focos en Perú| SERFOR
    Sistema -->|Consulta detecciones en Perú| FIRMS
    Sistema -->|Consulta la capa de peligro vigente| SENAMHI
    Sistema -->|Solicita imágenes y teselas para el mapa| Mapas
```

El panel reúne dos tipos de evidencia. Un foco indica una anomalía térmica registrada por satélite. Las zonas de SENAMHI proceden del índice meteorológico de incendios y tienen fecha de vigencia. El analista puede consultar ambas capas en el mismo mapa.

[Contenedores del sistema](Nivel2-DiagramadeContenedores.md) · [Interfaz del mapa](../06-implementacion/frontend/src/Mapa.jsx)
