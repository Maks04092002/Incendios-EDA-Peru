# Componentes arquitectónicos

## Módulos funcionales

| Módulo | Responsabilidad en el sistema |
| --- | --- |
| M1 · Gestión de Datos Satelitales | Consultar SERFOR y NASA FIRMS, normalizar los focos válidos y publicar `PuntoCalorDetectado`. |
| M2 · Gestión de Puntos de Calor | Persistir los eventos por tipo e identificador y consultar las observaciones con filtros. |
| M3 · Evaluación Experimental del Riesgo | Aplicar reglas versionadas por fuente. Los focos reales se registran con estado `NO_EVALUADO`. La estrategia de prueba calcula niveles experimentales con datos sintéticos. |
| M4 · Monitoreo Geoespacial | Mostrar focos, evaluaciones y avisos en el WebGIS. Superponer las zonas vigentes del FWI de SENAMHI y mostrar la última consulta a esa fuente. |
| M5 · Gestión de Alertas | Publicar avisos de revisión en el panel para los focos de SERFOR y las detecciones de FIRMS con confianza nominal o alta. El canal simulado registra entregas de prueba. |
| M6 · Administración del Sistema | Autenticar usuarios, controlar permisos por rol, gestionar configuración y consultar auditoría. |

## Unidades de ejecución

| Unidad | Tecnología y función |
| --- | --- |
| WebGIS | Cliente React con MapLibre GL JS. Obtiene los datos por REST y las teselas de NASA GIBS u OpenStreetMap. |
| API y vigilancia | FastAPI publica la API de consulta y administración. `Vigilancia` coordina la adquisición por fuente, con estado y fechas en PostgreSQL. |
| Broker distribuido | RabbitMQ distribuye los eventos y mantiene una cola para cada consumidor. |
| Consumidores | Tres procesos Python ejecutan los manejadores de `persistencia`, `procesamiento` y `alertas` en modo RabbitMQ. El modo local ejecuta los manejadores con `WorkerLocal`. |
| Almacenamiento | PostgreSQL/PostGIS conserva datos geográficos, producto meteorológico, usuarios y auditoría. Redis es una caché opcional para listados de focos. |

## Integración de las fuentes

| Proveedor | Entrada y tratamiento | Salida para el analista |
| --- | --- | --- |
| SERFOR | El adaptador consulta páginas GeoJSON del servicio ArcGIS REST. Conserva procedencia, jurisdicción y fecha de la observación. | Foco y aviso para verificar en campo. |
| NASA FIRMS | El adaptador consulta CSV del producto `VIIRS_NOAA20_NRT` con una clave en el servidor y filtra detecciones dentro del límite del Perú. | Foco con confianza de origen y aviso cuando corresponde. |
| SENAMHI | El adaptador consulta el FWI por WFS. Comprueba la fecha del producto y solicita geometrías cuando hay niveles elevados. | Áreas de peligro meteorológico con vigencia. Mientras espera un producto válido, el panel informa la hora de la última consulta. |

El diagrama de contenedores identifica qué componentes se comunican y por qué protocolo. El diagrama de código detalla las dependencias del evaluador. [Contenedores](../04-modelo-c4/Nivel2-DiagramadeContenedores.md) · [Código del evaluador](../04-modelo-c4/Nivel4-DiagramadeCodigo.md) · [Composición del backend](../06-implementacion/backend/app/infraestructura/composicion.py)
