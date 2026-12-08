# Cierre del incremento 06 — Sprint 2

> **Nota de vigencia · PRODUCT-RC3 · 07/12/2026.** El acta conserva resultados y pendientes del corte del incremento 06. El informe de Fase 9 enlaza evidencia posterior sin reatribuirla al incremento.
>
> [Trazabilidad definitiva](../../MATRIZ-TRAZABILIDAD-DEFINITIVA.md) · [Actualización y evidencia](../../INFORME-ACTUALIZACION-DOCUMENTAL.md) · [Manual de operación](../../MANUAL-DE-USO-Y-OPERACION.md) · [Contratos REST y EDA](../../referencia-backend/CATALOGO-ENDPOINTS-Y-CONTRATOS.md) · [Original de referencia](../../historial/794e455-documentacion-original.zip)

Fecha: 27 de noviembre de 2026. Alcance: primera versión funcional local, no cierre del Sprint 2 completo.

## Evidencia observada y resultados

| Comprobación | Resultado | Estado |
|---|---|---|
| Docker / PostgreSQL | Contenedor healthy; puerto 5434 | Observado |
| PostGIS | 3.7.0 habilitado | Observado |
| FastAPI | Startup complete, puerto 8001 | Observado |
| Swagger | Versión API 0.2.0, OpenAPI 3.1 | Observado |
| Salud | HTTP 200, almacenamiento postgresql-postgis | Observado |
| Autenticación | JWT, rol admin | Observado |
| Solicitud inválida | HTTP 401 | Observado |
| Ingesta demo | HTTP 202, 4 publicados, 1 rechazado, 0 fallos de publicación | Observado |
| Consulta de puntos | HTTP 200, registros FIXTURE_DEMO | Observado; total completo no visible en captura |
| Vista satelital MapLibre | Usuario confirma que mejoró y funciona | Reportado por usuario |
| Conteos SQL, SRID, deduplicación | Consultas indicadas | Resultado por adjuntar |
| Evaluación y alertas | Reglas experimentales y notificación simulada | Resultado por adjuntar |
| Pytest / cobertura | Usuario indica que finalizó el paso 20 | Salida y porcentaje no recibidos |

## Validación reproducible restante

Desde una terminal independiente:

```powershell
docker exec 06-implementacion-postgres-1 psql -U incendios -d incendios -P pager=off -c "SELECT tipo, COUNT(*) AS cantidad FROM incendios.registros GROUP BY tipo ORDER BY tipo;"
docker exec 06-implementacion-postgres-1 psql -U incendios -d incendios -P pager=off -c "SELECT lat, lon, ST_AsText(geom), ST_SRID(geom) FROM incendios.registros WHERE tipo='PuntoCalorDetectado';"
```

Repetir la ingesta demo y comparar el conteo de puntos antes/después. Con base inicialmente vacía se esperan cuatro puntos, no ocho. No confundir publicaciones con inserciones. Para probar alertas, utilizar base de pruebas separada y activar `alertas_demo` antes de ingesta. Ver README de implementación sección 8 para ejecutar pytest con base `incendios_test` y `--cov=app --cov-report=term-missing --cov-report=html` si se dispone de pytest-cov. No borrar el volumen de datos.

## Pendientes 07–09
RabbitMQ real, caché, análisis de base, integración NASA FIRMS, Jest obligatorio, CI/CD y validación de calidad con evidencias; documentar limitaciones y actualizar SDD. Antes de despliegue: TLS, secretos persistentes, roles de mínimo privilegio, CORS, proveedor cartográfico, revisión de seguridad y prueba en entorno autorizado. No hay modelo predictivo validado ni notificaciones reales.

## Control de versiones
Verificar `git status`, revisar cambios y excluir credenciales, tokens, capturas con Authorization, `.venv`, `node_modules`, `dist`, `.env` y reportes generados. Incluir lockfile. Registrar el incremento directamente en `main` según el flujo acordado. El commit no acredita por sí mismo que las pruebas hayan pasado.
