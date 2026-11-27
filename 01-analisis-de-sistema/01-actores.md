# Actores del Sistema

## Actores Humanos
| Actor | ¿Qué necesita realizar? |
| :--- | :--- |
| **Brigadista / Bombero Forestal** | Recibir notificaciones experimentales (SMS/Push, según canal disponible) con la ubicación reportada de puntos de calor, sin garantía de latencia ni precisión exacta. |
| **Analista COEN** | Monitorear el WebGIS y revisar evaluaciones experimentales. |
| **Analista INDECI** | Consultar y exportar información histórica para informes. |
| **Gestor Ambiental SERFOR / MINAM** | Consultar datos históricos, evaluar afectación de áreas naturales protegidas y descargar reportes. |
| **Administrador del Sistema** | Monitorear la salud de los nodos de mensajería (RabbitMQ), gestionar accesos (JWT) y configurar tópicos/colas regionales. |
| **Responsable de datos** | Conservar y consultar observaciones históricas. |

## Sistemas Externos y Fuentes de Datos
| Sistema Externo | Tipo de Integración | Función en el Sistema |
| :--- | :--- | :--- |
| **NASA FIRMS (VIIRS / MODIS)** | API REST / Polling | Ingesta continua de anomalías térmicas y puntos de calor activos. |
| **Copernicus (Sentinel-2/3)** | API REST / OData | Provisión de imágenes multiespectrales para cálculo de índices NDVI/NDWI. |
| **NOAA (GOES-16)** | Feeds en Tiempo Real | Datos satelitales geostacionarios de alta frecuencia temporal. |
| **SENAMHI** | API REST / Service | Datos meteorológicos locales (viento, humedad relativa, temperatura). |
| **Servicios de Notificación** | Webhook / SMTP / SMS Gateway | Difusión automatizada de alertas críticas a brigadas y autoridades. |

NASA FIRMS es la fuente inicial prevista. Copernicus, GOES-16 y SENAMHI son integraciones candidatas, no implementadas ni confirmadas para el alcance inicial.
