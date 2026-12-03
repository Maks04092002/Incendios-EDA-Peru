# Matriz de validación de atributos de calidad

Los umbrales proceden de `01-analisis-de-sistema/medicion-atributos-calidad.md`. Cuando ese documento indica “pendiente de línea base”, el valor no se convierte en criterio de cumplimiento.

| Atributo | Escenario | Métrica / umbral original | Herramienta | Resultado real | Estado | Evidencia e interpretación |
| --- | --- | --- | --- | --- | --- | --- |
| Rendimiento | EC-REN-01 / M-REN-03 | p50/p95/p99 REST; objetivo pendiente | `medir.py`, Redis, k6 | 30 lecturas: p50 123.092→79.482 ms; p95 159.511→112.767 ms con caché. Smoke k6: p95 global 182.49 ms; puntos 101.02 ms | Cumple parcialmente | Hay línea de lectura REST y smoke a 1 VU. Falta la carga de 1,000 eventos y tiempos recepción-confirmación. |
| Escalabilidad | EC-ESC-01 / M-ESC-01, M-ESC-02 | throughput por 1, 2 y N consumidores; cola sin crecimiento sostenido | k6, RabbitMQ | Smoke ejecutado a 1 VU: 38 solicitudes, 0 errores | Cumple parcialmente | Scripts permiten niveles 1..2,000 VUs; no hay medición de múltiples consumidores ni recursos. |
| Fiabilidad | EC-FIA-01 / M-FIA-01, M-FIA-02 | éxito, duplicados y recuperación; objetivos pendientes | RabbitMQ, SQL, Pytest | Dos ingestas: 4 puntos, 4 evaluaciones, 1 alerta; DLQ 0 | Cumple parcialmente | Validó flujo EDA y deduplicación. Falta reinicio, incidente real y tiempo de recuperación. |
| Disponibilidad | EC-DIS-01 / M-DIS-01, M-DIS-02 | disponibilidad y MTTR; RTO/RPO pendientes | Pytest, k6 recovery | Fallback de caché y reconexión cubiertos por prueba | Cumple parcialmente | No se interrumpieron servicios ni se calculó MTTR/porcentaje de disponibilidad. |
| Seguridad | EC-SEG-01 / M-SEG-01, M-SEG-02 | 100% casos definidos; 0 rutas sensibles sin protección | Jest, Pytest | Casos 401/403/422, usuario desactivado, exclusión de hashes y expiración JWT unitaria aprobados | Cumple parcialmente | Falta comprobar token expirado por HTTP, CORS y cada ruta sensible con rol analista. |
| Mantenibilidad | EC-MAN-01 / M-MAN-01, M-MAN-02 | cobertura y complejidad; línea base pendiente | Jest, pytest-cov | JS incluyendo mapa: 79.1% sentencias/77.69% ramas; Python histórico: 93.26% sentencias/72.87% ramas | Cumple parcialmente | El mapa se agregó a cobertura el 2/12; faltan la integración Jest en esta revisión, complejidad y sustitución controlada de adaptador. |
| Interoperabilidad | EC-INT-01 / M-INT-01, M-INT-02 | registros válidos y contratos conformes; objetivo pendiente | Pytest, OpenAPI | CSV válido/inválido, contratos y eventos ejercitados; 37 pruebas backend | Cumple parcialmente | NASA FIRMS fue simulado con fixtures/mocks. Consulta externa real pendiente por ausencia de clave autorizada. |
| Usabilidad | EC-USA-01 / M-USA-01, M-USA-02 | tareas, tiempo, errores y cuestionario; instrumento pendiente | React Testing Library | Estados de UI, filtros, exportación y sesión ejercitados | No ejecutado | Automatización de interfaz no reemplaza estudio con usuarios; faltan tareas observadas y cuestionario. |

## Criterio de lectura

**Cumple** significa que los casos y umbrales definidos para el alcance se ejecutaron y aprobaron. **Cumple parcialmente** señala evidencia útil sin cubrir todo el estímulo o métrica del escenario original. **No ejecutado** indica ausencia de evidencia suficiente. Ningún estado de esta tabla representa una garantía operacional de emergencia ni de producción.
