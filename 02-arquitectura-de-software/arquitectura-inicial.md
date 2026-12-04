# Arquitectura lógica inicial del sistema

## 1. Modelo en tres capas

El Sprint 1 organizó la solución en presentación, lógica de negocio y acceso a datos. El Sprint 2 conservó esa separación al implementar el WebGIS, la API y los consumidores de eventos. Esta vista muestra dónde reside cada responsabilidad. La secuencia de ejecución se detalla en la [vista dinámica C4](../04-modelo-c4/Vista-Dinamica-Secuencia.md).

```mermaid
flowchart TB
    subgraph Presentacion["1 · Presentación"]
        Web["WebGIS · React y MapLibre GL JS"]
        Api["Adaptador REST · FastAPI"]
        Web -->|HTTP y JSON| Api
    end
    subgraph Negocio["2 · Aplicación y dominio"]
        Focos["M1, M2, M3 y M5<br/>Ingesta, registro, evaluación y avisos"]
        Mapa["M4 · Consultas del mapa"]
        Admin["M6 · Usuarios y auditoría"]
    end
    subgraph Infra["3 · Integración e infraestructura"]
        Vigilancia["Vigilancia automática<br/>SERFOR, NASA FIRMS y SENAMHI"]
        Bus[("Broker de eventos")]
        DB[("PostgreSQL con PostGIS")]
    end
    Api --> Mapa
    Api --> Admin
    Api -->|Inicia la vigilancia al arrancar| Vigilancia
    Vigilancia -->|Incorpora focos| Focos
    Focos <-->|Publica y consume eventos| Bus
    Focos -->|Guarda registros| DB
    Vigilancia -->|Guarda FWI y estado| DB
    Mapa -->|Lee focos, avisos y FWI| DB
    Admin --> DB
```

## 2. Responsabilidades de las capas

| Capa | Implementación |
| --- | --- |
| Presentación | React y MapLibre GL JS muestran focos para verificar y áreas de peligro meteorológico. El navegador consulta la API con filtros de fecha y fuente. |
| Aplicación y dominio | La ingesta normaliza cada observación. El evaluador aplica la regla de SERFOR o NASA FIRMS y conserva el identificador del foco en los eventos derivados. La estrategia de niveles experimentales se ejercita con datos de prueba. |
| Acceso a datos e integración | Los adaptadores mantienen los formatos de los proveedores fuera de los casos de uso. PostgreSQL/PostGIS almacena los registros georreferenciados y el estado de vigilancia. Redis puede acelerar las consultas de listados de focos. |

## 3. Evolución hacia la arquitectura orientada a eventos

La API inicia la vigilancia al arrancar. En modo distribuido, RabbitMQ entrega los focos a procesos independientes para que puedan procesarlos y guardarlos mientras el usuario consulta los datos ya disponibles. En modo local, una cola en PostgreSQL y un trabajador en el proceso de la API ejecutan los mismos manejadores.

SENAMHI aporta un producto fechado. La vigilancia comprueba la vigencia del FWI en horario peruano y registra el resultado de la consulta directamente en PostgreSQL. La API reúne ambos recorridos para la lectura del mapa. [Vista de contenedores](../04-modelo-c4/Nivel2-DiagramadeContenedores.md)
