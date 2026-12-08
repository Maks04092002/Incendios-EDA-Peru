# 09. Validación de atributos de calidad

## Vigencia en PRODUCT-RC3 · 07/12/2026

El cierre de RC3 consolida las pruebas funcionales, mediciones Fase 4 y ensayos históricos. El plan pendiente identifica los ocho escenarios y conserva el estímulo original. 2.000 VUs quedan como objetivo configurado para un entorno autorizado.

[Estado del producto](../ESTADO-PRODUCTO.md) · [Matriz de calidad](MATRIZ-VALIDACION.md) · [Resultados de pruebas](../08-pruebas/RESULTADOS-PRUEBAS.md)

> La tabla siguiente es histórica. Para el estado vigente de los ocho atributos consulte la [matriz de calidad](MATRIZ-VALIDACION.md) y el [estado del producto](../ESTADO-PRODUCTO.md). Los ensayos posteriores llegaron a 10 usuarios virtuales; el escenario de 2.000 permanece sin ejecutar.

## Estado al 27 de noviembre de 2026

Esta carpeta traduce los escenarios del Sprint 1 a pruebas reproducibles y registra solo evidencia obtenida en el entorno local autorizado. Los scripts k6 están preparados para una progresión hasta 2,000 usuarios virtuales. Se ejecutó el smoke test a 1 VU; no se presentan valores de carga mayores ni capacidad de escalamiento como resultados reales.

| Escenario Sprint 1 | Estado | Evidencia disponible |
| --- | --- | --- |
| EC-REN-01 Rendimiento | Cumple parcialmente | Smoke k6: 1 VU, 38 solicitudes, 0 errores; p95 global 182.49 ms y p95 de puntos 101.02 ms. Redis/PostgreSQL: 30 lecturas, reducción media 34.66%. No mide 1,000 eventos EDA. |
| EC-ESC-01 Escalabilidad | Cumple parcialmente | Smoke k6 a 1 VU ejecutado; no hay medición con múltiples consumidores ni múltiples instancias. |
| EC-FIA-01 Fiabilidad | Cumple parcialmente | Flujo RabbitMQ real, ACK, deduplicación y DLQ vacío; reinicio controlado no medido. |
| EC-DIS-01 Disponibilidad | Cumple parcialmente | Fallback Redis y lógica de reconexión cubiertos por pruebas; no se midió MTTR ni disponibilidad. |
| EC-SEG-01 Seguridad | Cumple parcialmente | 401/403, JWT inválido y expirado a nivel unitario probados; faltan expiración por HTTP, CORS y cada ruta sensible con rol analista. |
| EC-MAN-01 Mantenibilidad | Cumple parcialmente | Jest con mapa: 79.1% sentencias; Pytest histórico: 93.26%. No se ejecutó el cambio controlado de adaptador. |
| EC-INT-01 Interoperabilidad | Cumple parcialmente | OpenAPI, eventos, CSV simulado y adaptador NASA con mocks; no hubo consulta NASA real. |
| EC-USA-01 Usabilidad | No ejecutado | Hay pruebas automatizadas de UI, pero no una evaluación con usuarios ni cuestionario. |

Un punto de calor es una observación satelital y no confirma por sí solo un incendio. Los niveles de riesgo y las alertas siguen siendo experimentales.

## Contenido

- [MATRIZ-VALIDACION.md](MATRIZ-VALIDACION.md): relación entre escenarios, métricas, umbrales originales y estado.
- [INFORME-FINAL.md](INFORME-FINAL.md): informe técnico del cierre.
- [escenarios/ESCENARIOS-SPRINT-1.md](escenarios/ESCENARIOS-SPRINT-1.md): diseño operativo de cada escenario.
- [k6/](k6): smoke, carga, estrés, escalabilidad y observación de recuperación.
- [resultados/RESULTADOS-REALES.md](resultados/RESULTADOS-REALES.md): datos reales ya disponibles y límites de interpretación.
- [seguridad/VALIDACION-SEGURIDAD.md](seguridad/VALIDACION-SEGURIDAD.md): alcance de las comprobaciones no destructivas.

## Ejecución segura de k6

Los scripts sólo consultan la API local y usan `GET /api/puntos-calor`; no generan ingestas, no llaman a NASA FIRMS y no contactan proveedores de mapas. Se requiere un usuario de pruebas y una API contra un esquema de pruebas aislado.

```powershell
$env:API_BASE_URL = 'http://127.0.0.1:8001'
$env:TEST_ADMIN_USER = 'admin'
$env:TEST_ADMIN_PASSWORD = '<credencial-de-prueba>'
k6 run .\09-validacion-atributos-calidad\k6\smoke.js
```

Si k6 se ejecuta desde su imagen Docker en Windows, la API temporal debe escuchar en `0.0.0.0` y `API_BASE_URL` debe ser `http://host.docker.internal:8001`. Esa adaptación solo habilita la conexión del contenedor al host local; no expone el servicio públicamente.

Para aumentar el nivel se cambia únicamente `SCENARIO_VUS` a uno de `1, 10, 50, 100, 200, 500, 1000, 2000`. Empiece por 1, guarde el JSON de salida, revise CPU, memoria, conexiones PostgreSQL y colas RabbitMQ, y sólo entonces incremente. Por ejemplo:

```powershell
$env:SCENARIO_VUS = '10'
$env:SCENARIO_DURATION = '1m'
k6 run --summary-export .\09-validacion-atributos-calidad\evidencias\k6-10vu.json .\09-validacion-atributos-calidad\k6\escalabilidad.js
```

El máximo configurado es 2,000 VUs; el máximo **realmente probado en esta entrega es 1 VU** durante el smoke test. Detenga la progresión si crece la tasa de errores, las colas se acumulan o el equipo se satura.

## Fuentes técnicas

- [Escenarios de k6](https://grafana.com/docs/k6/latest/using-k6/scenarios/)
- [Publisher confirms de RabbitMQ](https://www.rabbitmq.com/docs/publishers)
- [Cache-aside de Redis](https://redis.io/docs/latest/develop/use-cases/cache-aside/)
- [EXPLAIN de PostgreSQL](https://www.postgresql.org/docs/16/using-explain.html)
