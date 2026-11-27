# Resultados de pruebas — 27/11/2026

## Resultado consolidado

| Verificación | Resultado |
| --- | --- |
| `npm run test:coverage` con API de pruebas | 4 suites, 22 pruebas aprobadas, 0 omitidas |
| Jest: sentencias / ramas / funciones / líneas | 87.93% / 80.73% / 79.06% / 98.41% |
| `python -m pytest -q app/tests --cov=app --cov-branch` | 37 aprobadas, 1 advertencia de deprecación de Starlette |
| Pytest: sentencias / ramas / total combinado | 93.26% / 72.87% / 89% |
| `npm run build` | aprobado; Vite emitió la advertencia habitual por tamaño de bundle de MapLibre |

La meta técnica propuesta de 80% se alcanza para sentencias y ramas de Jest. Las funciones de la interfaz quedan en 79.06%; el código no cubierto se concentra en rutas de error y callbacks poco frecuentes de `App.jsx`. No se aplicaron exclusiones artificiales.

## Integración ejecutada

La suite Jest se ejecutó contra FastAPI en `127.0.0.1:8001`, con PostgreSQL/PostGIS y tres consumidores RabbitMQ apuntando a un esquema temporal. Se autenticó un administrador de prueba, se creó un analista, se verificó 403 administrativo, se ejecutó dos veces la ingesta demo y se confirmó la persistencia idempotente de 4 puntos, 4 evaluaciones y 1 alerta. Al terminar, las colas estaban sin mensajes pendientes ni no confirmados.

Pytest creó esquemas temporales por caso y el test Redis real generó una clave con namespace UUID que eliminó al finalizar. Las pruebas no alteraron el esquema operativo `incendios`.

## Informes

- [Resumen Jest](cobertura/jest/coverage-summary.json)
- [Resumen Pytest](cobertura/pytest/coverage-summary.json)
- Los HTML/LCOV/XML completos son ignorados por Git y se publican como artefactos desde CI.

## Pendientes

- La colección Postman está preparada, pero Newman no se instaló ni se ejecutó en esta máquina.
- GitHub Actions procesó correctamente el [run de la corrección CI](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) sobre `f5bf6bf`.
