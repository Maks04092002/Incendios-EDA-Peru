# Requisitos Funcionales

Los requisitos conservan sus identificadores del Sprint 1. El incremento implementado incluye el WebGIS en React y MapLibre, la API FastAPI y los consumidores de eventos. El alcance de cada flujo se detalla en la [vista dinámica C4](../04-modelo-c4/Vista-Dinamica-Secuencia.md).

| ID | Descripción |
| :--- | :--- |
| **RF01** | El sistema debe recibir y normalizar observaciones de puntos de calor de SERFOR y NASA FIRMS en Perú, conservando la identidad de la fuente y la fecha de observación. |
| **RF02** | El sistema debe publicar observaciones normalizadas como eventos mediante el broker configurado. |
| **RF03** | El sistema debe validar la estructura y la ubicación de cada observación antes de procesarla. |
| **RF04** | El sistema debe aplicar reglas versionadas según la fuente. SERFOR y NASA FIRMS generan resultados de revisión de focos. La evaluación experimental por nivel se aplica a datos de prueba. |
| **RF05** | El sistema debe correlacionar observaciones con capas territoriales disponibles, cuando esas fuentes sean integradas. |
| **RF06** | El sistema debe conservar observaciones, evaluaciones y alertas en almacenamiento geoespacial para consultas posteriores. |
| **RF07** | El sistema debe mostrar en el WebGIS los focos de SERFOR y NASA FIRMS, las evaluaciones registradas y el peligro meteorológico vigente de SENAMHI. |
| **RF08** | El sistema debe generar avisos de revisión en el panel para los focos de SERFOR y para detecciones de NASA FIRMS de confianza nominal o alta. El canal simulado permite probar la regla de notificación experimental. |
| **RF09** | El sistema debe permitir administrar usuarios, roles y parámetros operativos autorizados. |
| **RF10** | El sistema debe permitir consultar y exportar información histórica disponible. |

## Mapeo entre Historias de Usuario y Requisitos

| Historia | Requisitos relacionados |
| :--- | :--- |
| HU01 | RF06, RF07 |
| HU02 | RF04, RF08 |
| HU03 | RF05, RF07 |
| HU04 | RF09 |
| HU05 | RF06, RF10 |
| HU06 | RF01, RF02, RF03, RF06 |

## Reglas y límites de interpretación

- Un foco satelital requiere verificación en campo. La señal por sí sola permite ubicar un punto de interés.
- La capa de SENAMHI publica peligro meteorológico con fecha de vigencia. RF05 conserva como objetivo la correlación analítica con capas territoriales. La superposición en el mapa que implementa RF07 permite su lectura visual.
- La disponibilidad de la observación depende del proveedor. El procesamiento interno abarca ingesta, validación, evaluación y persistencia. La disponibilidad del aviso se comprueba al consultarlo en el panel.
- Las pruebas locales y sus límites de medición se detallan en el [estado del Sprint 2](../ESTADO-SPRINT-2.md).
