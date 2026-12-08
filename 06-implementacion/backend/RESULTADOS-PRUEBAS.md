# Resultados de pruebas del backend

> **Nota de vigencia · PRODUCT-RC3 · 07/12/2026.** Se preservan las ejecuciones históricas y sus denominadores. La ejecución RC3 aprobó 78 casos de Pytest, con entornos locales controlados. La cobertura debe compararse usando el mismo conjunto instrumentado.
>
> [Trazabilidad definitiva](../../../MATRIZ-TRAZABILIDAD-DEFINITIVA.md) · [Actualización y evidencia](../../../INFORME-ACTUALIZACION-DOCUMENTAL.md) · [Manual de operación](../../../MANUAL-DE-USO-Y-OPERACION.md) · [Contratos REST y EDA](../../../referencia-backend/CATALOGO-ENDPOINTS-Y-CONTRATOS.md) · [Original de referencia](../../../historial/794e455-documentacion-original.zip)

Actualizado el 27 de noviembre de 2026. Las evidencias transversales se centralizan en [08-pruebas](../../08-pruebas/RESULTADOS-PRUEBAS.md) y la infraestructura en [07-infraestructura](../../07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md).

## Ejecución final

Comando ejecutado en el backend, con PostgreSQL/PostGIS y Redis locales de pruebas:

```powershell
python -m pytest -q app/tests --cov=app --cov-branch
```

Resultado: **37 pruebas aprobadas**, **0 fallidas** y **1 advertencia de deprecación de Starlette**. Las pruebas que requieren base de datos crearon y eliminaron únicamente esquemas `test_<uuid>`; la comprobación Redis real utilizó y eliminó una clave con namespace UUID.

| Medida | Resultado |
|---|---:|
| Sentencias Python | 93.26% |
| Ramas Python | 72.87% |
| Cobertura combinada informada por coverage.py | 89% |

El alcance cubre dominio, validación de observaciones, PostgreSQL/PostGIS, filtros espaciales, API/Swagger, JWT y roles, deduplicación, Redis cache-aside, topología y semántica RabbitMQ, y adaptador NASA FIRMS con fixtures/mocks. La consulta externa a NASA permanece pendiente de una clave autorizada.

La prueba de flujo integral RabbitMQ se ejecutó separadamente con FastAPI temporal y tres consumidores; sus resultados están en [VALIDACION-RABBITMQ.md](../../07-infraestructura/VALIDACION-RABBITMQ.md). No se interpreta la cobertura como una garantía de producción.
