# Trazabilidad del incremento 06

> **Nota de vigencia · PRODUCT-RC3 · 07/12/2026.** Esta matriz queda como corte histórico. La trazabilidad definitiva asigna evidencia y estado RC3 a los 32 criterios sin modificar su definición.
>
> [Trazabilidad definitiva](../../MATRIZ-TRAZABILIDAD-DEFINITIVA.md) · [Actualización y evidencia](../../INFORME-ACTUALIZACION-DOCUMENTAL.md) · [Manual de operación](../../MANUAL-DE-USO-Y-OPERACION.md) · [Contratos REST y EDA](../../referencia-backend/CATALOGO-ENDPOINTS-Y-CONTRATOS.md) · [Original de referencia](../../historial/794e455-documentacion-original.zip)

> **Nota de vigencia (27/11/2026):** la matriz siguiente conserva el corte histórico del incremento 06. Los estados de “pendiente” reflejan la situación anterior a la infraestructura y pruebas finales. La trazabilidad actualizada de criterios SDD y resultados ejecutados está en [08-pruebas/MATRIZ-DE-PRUEBAS.md](../08-pruebas/MATRIZ-DE-PRUEBAS.md) y [09-validacion-atributos-calidad/MATRIZ-VALIDACION.md](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md).

La matriz original de pruebas refleja el estado previo a la ejecución local en Windows. Se observaron salud, autenticación, rechazo 401, ingesta válida e inválida y consulta HTTP 200; se reportó el mapa satelital funcional. Estos hechos no demuestran todos los criterios ni sustituyen el reporte Pytest final. Las siete pruebas de dominio aprobadas y nueve omitidas corresponden al entorno de preparación. El resultado local final de Pytest y cobertura no fue compartido. Mantener como pendientes las verificaciones específicas no respaldadas y actualizar las SDD cuando existan resultados completos.

| SDD / requisito | Código principal | Estado |
|---|---|---|
| SDD-001 / RF01-RF03 | `fuentes.py`, `modelos.py`, `IngestaSatelitalUseCase` | Dominio e ingesta demo observados; NASA/RabbitMQ real pendiente |
| SDD-002 / RF06, RF10 | `postgres_repo.py`, `RegistrarEventoUseCase` | Consulta por API observada; geometría de registros y deduplicación por confirmar |
| SDD-003 / RF04-RF05 | `estrategias.py`, `EvaluadorRiesgoService` | Regla ficticia de fuente real NO_EVALUADO comprobada; integración y contexto oficial pendientes |
| SDD-004 / RF05, RF07, RF10 | `api.py`, `frontend/src/` | Consulta REST observada; WebGIS satelital reportado; filtros y build por documentar |
| SDD-005 / RF08 | `GestionarAlertasUseCase`, `notificacion.py` | Canal simulado preparado; integración y fallo del canal pendientes |
| SDD-006 / RF09 | `seguridad.py`, `api.py`, `postgres_repo.py` | JWT y rechazo 401 observados; roles, usuarios y auditoría por confirmar |

## Matriz de criterios de aceptación (32)

Las referencias a comprobaciones de integración que siguen corresponden a pruebas históricas o casos preparados; no implican que se hayan ejecutado con PostgreSQL en Windows. Consultar el cierre para evidencias actuales.

| Criterio | Evidencia automatizada / estado |
|---|---|
| CA-001-01 | `test_flujo_eda_y_deduplicacion`, `test_identidad_y_faltantes` — pendiente de revalidación con PostGIS (antes comprobado local) |
| CA-001-02 | `test_coordenadas_invalidas` — comprobado |
| CA-001-03 | `test_identidad_y_faltantes` — fecha ausente comprobada; fuente vacía no probada específicamente |
| CA-001-04 | `test_publicacion_fallida` — doble intento con puerto fallido; RabbitMQ real pendiente |
| CA-001-05 | `test_identidad_y_faltantes`, `test_flujo_eda_y_deduplicacion` — pendiente de revalidación con PostGIS (antes comprobado local) |
| CA-002-01 | `test_flujo_eda_y_deduplicacion` — campos locales comprobados, geometría PostGIS implementada, prueba pendiente |
| CA-002-02 | `test_flujo_eda_y_deduplicacion` — pendiente de revalidación con PostGIS (antes comprobado local) |
| CA-002-03 | `test_correlacion_fuera_de_orden` — pendiente de revalidación con PostGIS (antes comprobado local) |
| CA-002-04 | `test_reintentos_y_fallidos` — fallo genérico de handler; corte real de DB pendiente |
| CA-002-05 | `test_filtros_detalle_exportacion` — pendiente de revalidación con PostGIS (antes comprobado local) |
| CA-003-01 | `test_flujo_eda_y_deduplicacion` — regla demo comprobada indirectamente; tabla completa/versionado adicional pendiente |
| CA-003-02 | `test_flujo_eda_y_deduplicacion`, `test_nasa_no_evaluado` — comprobado |
| CA-003-03 | Pendiente — no se integraron capas |
| CA-003-04 | `test_flujo_eda_y_deduplicacion`, `test_filtros_detalle_exportacion` — con/sin alertas comprobado |
| CA-003-05 | `test_flujo_eda_y_deduplicacion` — pendiente de revalidación con PostGIS (antes comprobado local) con configuración estable; reentrega RabbitMQ pendiente |
| CA-004-01 | WebGIS visualizado según usuario; criterios completos por verificar |
| CA-004-02 | `test_filtros_detalle_exportacion` — REST comprobado; interfaz pendiente |
| CA-004-03 | `test_filtros_detalle_exportacion` — 200/404 comprobado |
| CA-004-04 | `test_filtros_detalle_exportacion` — conteo CSV comprobado; comparar todos los campos en 08 |
| CA-004-05 | `test_filtros_detalle_exportacion` — 422 comprobado para paginación y extensión |
| CA-004-06 | `test_filtros_detalle_exportacion` — disponibilidad falsa comprobada por API |
| CA-005-01 | `test_flujo_eda_y_deduplicacion` — simulación comprobada |
| CA-005-02 | `test_flujo_eda_y_deduplicacion` — duplicado evitado localmente |
| CA-005-03 | Pendiente — fallo de notificador y su estado específico |
| CA-005-04 | `test_flujo_eda_y_deduplicacion` — advertencia comprobada; verificar todos los campos del mensaje en 08 |
| CA-005-05 | `test_flujo_eda_y_deduplicacion` — consulta autorizada y estado comprobados |
| CA-006-01 | Fixture `entorno` — token y autenticación comprobados |
| CA-006-02 | `test_autorizacion_y_auditoria` — 401 comprobado |
| CA-006-03 | `test_autorizacion_y_auditoria` — 403 comprobado |
| CA-006-04 | `test_autorizacion_y_auditoria` — persistencia de usuario/configuración y auditoría |
| CA-006-05 | `test_autorizacion_y_auditoria` — ausencia de token y usuario desactivado comprobados; expiración/firma inválida pendientes |
| CA-006-06 | `test_autorizacion_y_auditoria` — entrada inválida 422 comprobada; verificar valor anterior explícitamente en 08 |

## Evidencias requeridas de la guía

- Actividades 1 y 2: flujo local preparado sobre PostgreSQL y organización de capas; adaptador RabbitMQ preparado, validación externa pendiente.
- Actividad 3: SDD en carpeta 05 y matriz anterior.
- Actividad 4: endpoints y OpenAPI generado.
- Actividad 6: patrones y principios identificados en README.
- Actividades 5, 7 y 8: se completarán en 07–09. Las pruebas Pytest iniciales no equivalen a Jest ni a mediciones de atributos de calidad.

## Comprobaciones adicionales de esta versión

- `test_geometria_y_filtro_espacial`: SRID 4326, coordenadas, existencia del índice GiST, filtro espacial y salud; pendiente.
- `test_usuario_duplicado`: conflicto HTTP 409 en PostgreSQL; pendiente.
- Ver resultados actuales en `backend/RESULTADOS-PRUEBAS.md`. No se recibió el reporte de cobertura local del backend PostgreSQL.
