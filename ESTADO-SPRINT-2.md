# Estado del Sprint 2

Cierre inicial del 27 de noviembre de 2026. Revisión y validación local del 4 de diciembre de 2026.

| Requisito académico | Estado | Evidencia |
|---|---|---|
| Estilo EDA, Clean Architecture y patrones | Cumple | [Arquitectura](02-arquitectura-de-software/estilo-arquitectonico.md), capas de dominio, aplicación, adaptadores e infraestructura |
| SDD con criterios de aceptación | Cumple | [05-especificaciones-sdd](05-especificaciones-sdd/README.md), [matriz de pruebas](08-pruebas/MATRIZ-DE-PRUEBAS.md) |
| REST y OpenAPI | Cumple | [openapi.json](06-implementacion/openapi.json), Swagger local |
| PostgreSQL/PostGIS y Redis | Cumple | [resultados 07](07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md) |
| Flujo EDA con RabbitMQ | Cumple | Tres consumidores verificados en un broker aislado durante la revisión. [Validación original](07-infraestructura/VALIDACION-RABBITMQ.md) |
| Jest y reporte de cobertura | Validado en local | 25 pruebas aprobadas, incluidas 6 REST. La configuración predeterminada incluye `Acceso.jsx` y `Vigilancia.jsx`. Cobertura de 75.67% de sentencias, 72.50% de ramas y 79.43% de líneas. [Resumen](08-pruebas/cobertura/jest/coverage-summary.json) |
| Pytest y cobertura backend | Validado en local | 56 pruebas aprobadas con PostGIS y Redis. Cobertura combinada del 87.04% con medición de ramas. [Resumen](08-pruebas/cobertura/pytest/coverage-summary.json) |
| Postman y pruebas REST | Validado en local | 16 solicitudes y 16 aserciones aprobadas en Newman con datos demo y cuenta analista de prueba. [Colección](08-pruebas/postman/Incendios-EDA-Peru.postman_collection.json) |
| CI en GitHub Actions | Configurado y validado en una revisión anterior | [Workflow](.github/workflows/ci.yml) y [ejecución exitosa](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) sobre `f5bf6bf`. La configuración actual separa las pruebas de las consultas externas. |
| Escenarios de carga k6 hasta 2,000 VUs | Configurados; carga validada hasta 10 VUs | La progresión completó 1 y 10 VUs. A 10 VUs se registraron 94 solicitudes, 0 errores y p95 global de 697.19 ms. Se detuvo antes de 50 al medir 374 MiB libres. [Evidencia de carga](09-validacion-atributos-calidad/evidencias/k6-progresion-2026-12-04.md) |
| Atributos de calidad de Sprint 1 | Parcial | [matriz final](09-validacion-atributos-calidad/MATRIZ-VALIDACION.md) |

## Seis módulos conservados

| Módulo | Alcance revisado |
|---|---|
| M1. Ingesta de observaciones satelitales | Adaptadores, validación y publicación EDA. Ingesta demo por API y adquisición automática de SERFOR y NASA FIRMS. |
| M2. Persistencia y gestión de puntos de calor | PostGIS, identidad estable, filtros espaciales y deduplicación por reentrega. |
| M3. Evaluación experimental del riesgo | Evaluación versionada y trazable. El peligro meteorológico del SENAMHI se presenta como una capa aparte. |
| M4. Monitoreo geoespacial WebGIS | Mapa, selección de capas, filtros, consulta y exportación CSV. Estado de cada fuente en el panel. |
| M5. Generación y gestión de alertas | Canal simulado del Sprint 2 y avisos de revisión de focos en el panel. |
| M6. Administración y autenticación | JWT, usuarios, roles y auditoría. El analista consulta información autenticada; las operaciones administrativas requieren el rol administrador. |

## Resultados consolidados

- RabbitMQ: exchange `incendios.eventos`, tres colas de trabajo y una DLQ; publicación, entrega, ACK y persistencia comprobados en un esquema temporal aislado. Después de doble ingesta demo se conservaron 4 puntos, 4 evaluaciones y 1 alerta sin duplicados.
- Redis: PING autenticado, cache miss/hit, TTL y expiración comprobados. En 30 lecturas iguales, la media fue 123.395 ms sin caché y 80.624 ms con caché.
- PostgreSQL/PostGIS: 8 registros existentes examinados, sin claves `(tipo,id)` duplicadas; índices B-tree y GiST presentes. Los planes observados usaron `idx_registros_fuente` y `idx_registros_geom`.
- La revisión del 4/12 reprodujo la persistencia RabbitMQ en un esquema aislado. La doble ingesta demo y una observación FIRMS de prueba repetida conservaron 5 puntos, 5 evaluaciones y 2 alertas. La DLQ quedó vacía.
- Jest incluyó la integración REST y el build Vite terminó correctamente. Newman aprobó los casos de consulta, exportación, entradas inválidas y acceso administrativo denegado al analista.
- La primera verificación real de NASA FIRMS registró 64 focos en Perú y 37 avisos de revisión. SERFOR y FIRMS se consultan automáticamente. La capa del SENAMHI depende del boletín vigente del proveedor. [Vigilancia automática](06-implementacion/README.md#vigilancia-automática-del-perú)
- El acceso y el panel se rediseñaron después del cierre inicial. El mapa permite distinguir las señales satelitales por verificar de las condiciones de peligro meteorológico.
- SERFOR conserva las filas válidas de un lote cuando encuentra registros incompletos. La prueba de regresión cubre el motivo del rechazo y la paginación.
- Ocho rutas administrativas devolvieron 401 sin sesión y 403 con rol analista. La API rechazó un JWT vencido y verificó orígenes CORS permitidos y excluidos. El consumidor de persistencia procesó la cola pendiente en 1.016 segundos tras un reinicio de prueba, sin duplicados ni mensajes fallidos. [Evidencia de seguridad y recuperación](09-validacion-atributos-calidad/evidencias/seguridad-recuperacion-2026-12-04.json)
- Un consumidor de persistencia drenó un lote de 24 observaciones a 15.99 persistencias por segundo. La memoria bajó a 103 MiB libres antes de repetir con dos consumidores. [Resultado del lote](09-validacion-atributos-calidad/evidencias/escalabilidad-persistencia-2026-12-04.json)

## Pendientes verificables

1. Registrar una ejecución del CI de esta revisión al publicarla.
2. Continuar la carga a partir de 50 VUs en un entorno con memoria suficiente. Los escalones hasta 2.000 VUs están configurados.
3. Repetir el lote con dos y tres consumidores en un entorno con memoria suficiente y ejecutar el ensayo de 1.000 eventos del Sprint 1.
4. Definir RTO/RPO y medir la caída y recuperación de la API completa. El ensayo local cubrió el reinicio de un consumidor de persistencia.
5. Hacer un estudio de usabilidad con participantes e instrumento acordado.

Los secretos se guardan en configuración privada. El sistema diferencia las alertas demo de los avisos de revisión en el panel.
