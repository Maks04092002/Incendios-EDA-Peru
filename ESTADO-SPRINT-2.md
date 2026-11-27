# Estado del Sprint 2

Fecha de consolidación: 27 de noviembre de 2026. Este documento diferencia lo ejecutado de lo configurado y de lo pendiente.

| Requisito académico | Estado | Evidencia |
|---|---|---|
| Estilo EDA, Clean Architecture y patrones | Cumple | [arquitectura](02-arquitectura-de-software/estilo-arquitectonico.md), `06-implementacion/backend/app` |
| SDD con criterios de aceptación | Cumple | [05-especificaciones-sdd](05-especificaciones-sdd/README.md), [matriz de pruebas](08-pruebas/MATRIZ-DE-PRUEBAS.md) |
| REST y OpenAPI | Cumple | [openapi.json](06-implementacion/openapi.json), Swagger local |
| PostgreSQL/PostGIS y Redis | Cumple | [resultados 07](07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md) |
| Flujo EDA con RabbitMQ | Cumple | [validación RabbitMQ](07-infraestructura/VALIDACION-RABBITMQ.md) |
| Jest y reporte de cobertura | Cumple | 22 pruebas; [resumen Jest](08-pruebas/cobertura/jest/coverage-summary.json) |
| Pytest y cobertura backend | Cumple | 37 pruebas; [resumen Pytest](08-pruebas/cobertura/pytest/coverage-summary.json) |
| Postman y pruebas REST | Cumple | [colección](08-pruebas/postman/Incendios-EDA-Peru.postman_collection.json) |
| CI en GitHub Actions | Cumple | [workflow](.github/workflows/ci.yml); [run exitoso](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) sobre `f5bf6bf` |
| Escenarios de carga k6 hasta 2,000 VUs | Configurado | [scripts](09-validacion-atributos-calidad/k6/); el nivel real depende de ejecución documentada |
| Atributos de calidad de Sprint 1 | Parcial | [matriz final](09-validacion-atributos-calidad/MATRIZ-VALIDACION.md) |

## Resultados consolidados

- RabbitMQ: exchange `incendios.eventos`, tres colas de trabajo y una DLQ; publicación, entrega, ACK y persistencia comprobados en un esquema temporal aislado. Después de doble ingesta demo se conservaron 4 puntos, 4 evaluaciones y 1 alerta sin duplicados.
- Redis: PING autenticado, cache miss/hit, TTL y expiración comprobados. En 30 lecturas iguales, la media fue 123.395 ms sin caché y 80.624 ms con caché.
- PostgreSQL/PostGIS: 8 registros existentes examinados, sin claves `(tipo,id)` duplicadas; índices B-tree y GiST presentes. Los planes observados usaron `idx_registros_fuente` y `idx_registros_geom`.
- Frontend: Jest ejecutó 22 pruebas y el build Vite terminó correctamente.
- Backend: Pytest ejecutó 37 pruebas de dominio, API, PostGIS, Redis, RabbitMQ y NASA FIRMS simulado.

## Pendientes verificables

1. Ejecutar una consulta real limitada a NASA FIRMS al disponer de una clave autorizada.
2. Observar el primer resultado remoto de GitHub Actions después del push y registrar su URL/estado.
3. Ejecutar la progresión de k6 según capacidad local y registrar CPU, memoria, colas y resultados por nivel.
4. Comparar uno, dos y más consumidores bajo la misma carga antes de afirmar escalabilidad horizontal.
5. Definir RTO/RPO y realizar pruebas de interrupción en un entorno aislado.
6. Hacer estudio de usabilidad con participantes e instrumento acordado.

No se versionan `.env.local`, contraseñas, claves NASA FIRMS ni tokens. Los datos demo son ficticios y las alertas son simuladas.
