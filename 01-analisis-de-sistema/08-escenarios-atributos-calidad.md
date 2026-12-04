# Escenarios de Calidad

Los escenarios y objetivos se definieron en el Sprint 1. El Sprint 2 aportó pruebas locales de carga REST, reentrega y deduplicación, control de acceso, cobertura y contratos. El [estado del Sprint 2](../ESTADO-SPRINT-2.md) identifica las mediciones realizadas y las pendientes para cada objetivo.

| ID | Atributo | Estímulo y entorno | Artefacto | Respuesta esperada | Medida y objetivo |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EC-REN-01 | Rendimiento | 1000 observaciones simuladas en entorno local con RabbitMQ y un consumidor | Procesamiento | Consumir, validar, evaluar y confirmar eventos válidos | p95 desde recepción hasta confirmación; pendiente de línea base |
| EC-ESC-01 | Escalabilidad | Misma carga con 1, 2 y N consumidores | Broker y consumidores | Aumentar capacidad sin pérdida ni crecimiento sostenido de cola | throughput, cola, CPU y memoria; comparar contra línea base |
| EC-FIA-01 | Fiabilidad | Reinicio del consumidor y mensajes duplicados | Consumidor y repositorio | Reintentar, confirmar solo tras procesar e impedir duplicación | éxito, duplicados, recuperados y tiempo de recuperación |
| EC-DIS-01 | Disponibilidad | Interrupción controlada de API o consumidor | API y servicio de procesamiento | Recuperar el servicio y conservar el estado permitido | disponibilidad y MTTR; RTO/RPO pendientes de definir |
| EC-SEG-01 | Seguridad | Solicitudes con credenciales, roles y entradas válidas/ inválidas | API y administración | Autorizar solo operaciones permitidas y registrar accesos | porcentaje de autorizaciones correctas y rutas sensibles protegidas |
| EC-MAN-01 | Mantenibilidad | Sustituir un adaptador mediante un cambio controlado | Dominio y adaptadores | Mantener reglas de dominio y limitar pruebas afectadas | cobertura, complejidad, dependencias y pruebas afectadas |
| EC-INT-01 | Interoperabilidad | CSV de FIRMS, respuestas de SERFOR y GeoJSON de SENAMHI válidos o inválidos, y versiones de contrato | Adaptador y eventos | Normalizar los focos, validar la fecha del producto meteorológico y registrar los resultados de consulta | registros válidos, mensajes conformes y errores de integración |
| EC-USA-01 | Usabilidad | Usuarios de prueba ejecutan consulta, filtro y lectura de alerta | WebGIS | Completar tareas sin ambigüedad crítica | tareas completadas, tiempo, errores y cuestionario definido |

Los procedimientos y plantillas de resultados están en
[medicion-atributos-calidad.md](medicion-atributos-calidad.md).
