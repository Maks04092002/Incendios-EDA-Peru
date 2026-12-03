# Matriz de pruebas y trazabilidad

Resultados ejecutados el 27/11/2026 en un esquema temporal y servicios locales. `Aprobado` indica que el caso terminó correctamente; no sustituye una validación de producción.

| ID | Módulo / criterio SDD | Caso y dato | Resultado esperado | Resultado obtenido | Estado | Herramienta / evidencia |
| --- | --- | --- | --- | --- | --- | --- |
| PT-001 | Ingesta / CA-001-01 | Fixture demo válido | Publica eventos conformes | 4 publicados | Aprobado | Pytest `test_flujo_eda_y_deduplicacion`; Jest integración |
| PT-002 | Ingesta / CA-001-02, CA-001-03 | Latitud 91, longitud 181, `NaN` y fecha ausente | Rechazo sin publicar | Casos rechazados | Aprobado | Pytest `test_coordenadas_invalidas`, `test_identidad_y_faltantes` |
| PT-003 | Ingesta / CA-001-04 | Publicador simulado no disponible | Fallo trazable, sin éxito falso | `fallos_publicacion=4` | Aprobado | Pytest `test_publicacion_fallida` |
| PT-004 | Puntos / CA-002-01, CA-002-02 | Reingesta del mismo fixture | Un registro por identidad | 4 puntos únicos tras dos ingestas | Aprobado | Pytest y Jest integración |
| PT-005 | Puntos / CA-002-03 | Evaluación antes del punto | Correlación posterior | Evaluación correlacionada | Aprobado | Pytest `test_correlacion_fuera_de_orden` |
| PT-006 | Riesgo / CA-003-01, CA-003-02 | Fixture demo y fuente NASA representativa | Nivel experimental o `NO_EVALUADO` | Regla y caso no evaluado validados | Aprobado | Pytest `test_nasa_no_evaluado` |
| PT-007 | Alertas / CA-005-01, CA-005-02, CA-005-05 | Alertas demo y reingesta | Una notificación simulada sin duplicado | 1 alerta/notificación | Aprobado | Pytest/Jest integración |
| PT-008 | Monitoreo / CA-004-02 a CA-004-06 | Filtros, detalle, exportación y capas | Datos correctos; 404/422 en negativos | Contratos cumplidos | Aprobado | Pytest `test_filtros_detalle_exportacion`; Jest integración |
| PT-009 | Administración / CA-006-01,02,03,05,06 | Login, JWT inválido, analista y entrada booleana inválida | 200/401/403/422 según contrato | Códigos correctos | Aprobado | Pytest `test_autorizacion_y_auditoria`; Jest integración |
| PT-010 | WebGIS / CA-004-01 | Datos, filtros, carga, sesión y ausencia de datos | Representación y estados comprensibles | 7 pruebas de componente aprobadas | Aprobado | Jest `App.test.jsx`, `map-data.test.js` |
| PT-011 | Redis | Miss, hit, TTL 2 s, expiración y fallback | Claves aisladas y retorno al repositorio | Casos unitarios y Redis real correctos | Aprobado | Pytest `test_cache_redis.py` |
| PT-012 | RabbitMQ | Topología, ACK, reintento y dead letter | ACK tras handler; `nack` tras 3 fallos | Casos simulados y flujo real validados | Aprobado | Pytest `test_broker_rabbit.py`; `07-infraestructura/VALIDACION-RABBITMQ.md` |
| PT-013 | NASA FIRMS | CSV Perú simulado, errores de red, 403, 429, 500, 503 y timeout | Reintentos acotados y error sin secreto | Casos simulados aprobados; consulta externa pendiente | Parcial | Pytest `test_firms_adapter.py` |
| PT-014 | Contrato | OpenAPI y Swagger | Rutas expuestas | Documentación accesible | Aprobado | Pytest `test_openapi_contract.py`; Jest integración |
| PT-015 | Postman | Colección API en ambiente local | Ejecución manual reproducible | Colección preparada; no ejecutada con Newman | No ejecutado | `postman/` |

Los criterios que requieren fallo real de PostgreSQL, recuperación medida del broker o múltiples consumidores en carga pertenecen a la matriz de calidad de `09-validacion-atributos-calidad` y se documentan allí como parciales o no ejecutados cuando corresponda.
