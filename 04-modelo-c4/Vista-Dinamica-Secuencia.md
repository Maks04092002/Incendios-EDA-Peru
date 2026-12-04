# Vista dinámica — De las fuentes al mapa

## Un foco satelital que genera un aviso

El ejemplo sigue una detección de NASA FIRMS con confianza nominal o alta en el modo RabbitMQ. La vigilancia normaliza la observación y conserva su identificador a lo largo del flujo. Los consumidores de persistencia y procesamiento reciben copias independientes.

```mermaid
sequenceDiagram
    participant F as NASA FIRMS
    participant A as API y vigilancia
    participant Q as RabbitMQ
    participant P as Procesamiento
    participant S as Persistencia
    participant D as PostgreSQL/PostGIS
    participant W as WebGIS

    A->>F: Consultar focos en Perú
    F-->>A: Observación VIIRS
    A->>A: Normalizar y crear el evento
    A->>Q: PuntoCalorDetectado
    par Registrar el punto
        Q-->>S: PuntoCalorDetectado
        S->>D: Guardar observación
    and Evaluar la observación
        Q-->>P: PuntoCalorDetectado
        P->>Q: EvaluacionRiesgoCalculada<br/>NO_EVALUADO
        P->>Q: AlertaGenerada<br/>REVISAR
    end
    Q-->>S: EvaluacionRiesgoCalculada<br/>y AlertaGenerada
    S->>D: Guardar evaluación y aviso
    W->>A: Consultar focos, evaluaciones y avisos
    A->>D: Leer registros
    D-->>A: Puntos y resultados persistidos
    A-->>W: Datos para el mapa y los avisos
```

El orden de entrega puede variar entre consumidores. Cada consumidor confirma su entrega después de completar el manejador. La persistencia evita duplicados por tipo e identificador. El consumidor de alertas también recibe `AlertaGenerada` y solo invoca el notificador para el canal `SIMULADO`. La lectura ilustrada corresponde a una consulta sin resultado previo en caché.

## El boletín meteorológico de SENAMHI

La API guarda el producto FWI y el resultado de cada consulta. El WebGIS puede mostrar cuándo se hizo el último intento incluso mientras espera un boletín vigente.

```mermaid
sequenceDiagram
    participant A as API y vigilancia
    participant M as SENAMHI
    participant D as PostgreSQL
    participant W as WebGIS

    A->>D: Registrar inicio de la consulta
    A->>M: Solicitar la capa FWI por WFS
    M-->>A: Fecha del producto y niveles de peligro
    alt Producto vigente en Perú
        opt Hay niveles elevados
            A->>M: Solicitar geometrías de esos niveles
            M-->>A: Polígonos de peligro
        end
        A->>D: Guardar producto vigente y programar consulta en una hora
    else Producto vencido
        A->>D: Registrar intento fallido y programar reintento en cinco minutos
    end
    W->>A: GET /api/vigilancia
    A->>D: Leer estado y producto almacenado
    A-->>W: Última consulta y producto si conserva vigencia
```

[Consulta de SENAMHI](../06-implementacion/backend/app/adaptadores/senamhi.py) · [Vigilancia automática](../06-implementacion/backend/app/infraestructura/vigilancia.py) · [Consulta y presentación en el WebGIS](../06-implementacion/frontend/src/App.jsx)
