# 05. Especificaciones SDD — Sprint 2

> **Revisión del 4/12/2026:** los seis SDD enlazan el código implementado y sus evidencias. Para consultar pruebas ejecutadas y criterios pendientes, abre la [matriz actual de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) y el [estado del Sprint 2](../ESTADO-SPRINT-2.md).

**Proyecto:** Diseño, implementación y despliegue de una arquitectura de software orientada a eventos para el monitoreo de puntos de calor satelitales y generación de alertas de riesgo de incendios forestales en el Perú.  
**Curso:** Arquitectura de Software (IS-488) · UNSCH · 2026-II  
**Versión:** 0.2 — trazabilidad de la implementación local.

## 1. Propósito

La actividad 3 de la guía ENTREGABLE-SPRINT-2.pdf exige especificaciones SDD de las funcionalidades implementadas, con criterios de aceptación y tareas técnicas. Esta carpeta conserva una especificación por módulo y vincula sus decisiones, pruebas y evidencias con el alcance implementado. La guía no fija una plantilla ni una cantidad de SDD; se propone una por módulo funcional para mantener continuidad con el Sprint 1.

## 2. Índice y trazabilidad

| SDD | Módulo | Historias | Requisitos | Estado |
|---|---|---|---|---|
| [SDD-001](SDD-001-ingesta-satelital.md) | M1 — Gestión de Datos Satelitales | HU06 | RF01, RF02, RF03 | Implementación local |
| [SDD-002](SDD-002-puntos-calor.md) | M2 — Gestión de Puntos de Calor | HU01, HU05, HU06 | RF06, RF10 (consulta y conservación compartidas con M4) | Implementación local |
| [SDD-003](SDD-003-evaluacion-riesgo.md) | M3 — Evaluación Experimental del Riesgo | HU02, HU01, HU03 | RF04, RF05 (cuando existan capas integradas) | Implementación local |
| [SDD-004](SDD-004-monitoreo.md) | M4 — Monitoreo Geoespacial | HU01, HU03, HU05 | RF05, RF07, RF10; depende de RF06 | Implementación local |
| [SDD-005](SDD-005-alertas.md) | M5 — Gestión de Alertas | HU02 | RF08; depende de RF04 y RF06 | Implementación local |
| [SDD-006](SDD-006-administracion.md) | M6 — Administración del Sistema | HU04 | RF09 | Implementación local |

La matriz cubre RF01–RF10 y HU01–HU06 como alcance previsto. RF05 es condicional a las capas territoriales disponibles; RF10 comparte responsabilidades entre M2 (lectura) y M4 (interfaz y exportación). La cobertura documental no equivale a funcionalidad implementada.

## 3. Arquitectura de referencia

- EDA con RabbitMQ (ADR-001); procesamiento de flujo (ADR-002); PostgreSQL/PostGIS (ADR-003); Clean Architecture y puertos/adaptadores (ADR-004).
- Tecnologías previstas en Sprint 1: Python/FastAPI, React/Leaflet, NASA FIRMS. El boilerplate Angular/TypeScript es demostración académica local, no implementación definitiva.
- M2 es responsable de la persistencia de los eventos de negocio; M3 no escribe directamente sus evaluaciones en la base de datos. M4 y M6 utilizan REST.
- Eventos ya documentados: `PuntoCalorDetectado` (M1 publica; M2 y M3 consumen), `EvaluacionRiesgoCalculada` (M3 publica; M2 consume), `AlertaGenerada` (M3 publica; M2 y M5 consumen). No se agregan eventos nuevos como decisiones aprobadas.

```mermaid
flowchart LR
  F[NASA FIRMS] --> M1[M1 Ingesta]
  M1 -->|PuntoCalorDetectado| B[(RabbitMQ)]
  B -->|PuntoCalorDetectado| M2[M2 Persistencia]
  B -->|PuntoCalorDetectado| M3[M3 Evaluación]
  M3 -->|EvaluacionRiesgoCalculada / AlertaGenerada| B
  B -->|EvaluacionRiesgoCalculada / AlertaGenerada| M2
  B -->|AlertaGenerada| M5[M5 Alertas]
  M2 --> DB[(PostgreSQL + PostGIS)]
  M4[M4 WebGIS / API] -->|Consulta| DB
  M6[M6 Administración / API] -->|Administración| DB
  M5 --> N[Canal de prueba]
```

## 4. Reglas transversales propuestas para implementación

- Definir el contrato versionado de los tres eventos, con identidad estable de observación, identificador de evento, correlación, timestamps y payload. Acordar el mecanismo de deduplicación, confirmaciones, reintentos, orden distinto entre consumidores y recuperación de publicaciones antes de programar la integración. No se promete entrega exactamente una vez.
- Una observación satelital no confirma un incendio. Los niveles y reglas se evalúan de forma experimental y no se usan para decisiones operativas sin validación. `NO_EVALUADO` es un estado propuesto para datos insuficientes, no un nivel de riesgo.
- Los endpoints descritos son candidatos; el contrato OpenAPI final deberá indicar rutas, parámetros, autorización, códigos y esquemas reales. Los errores no deben exponer secretos.
- La estrategia de caché se decidirá y evaluará con las consultas reales (comparación con/sin caché, coherencia, TTL/invalidation y carga). Redis es una alternativa, no una decisión adoptada ni requisito textual de la guía.
- Las pruebas de carga progresiva hasta 2 000 usuarios virtuales indicadas por la guía se ejecutarán en ambiente local o de pruebas autorizado; no contra NASA FIRMS ni canales reales. Respetar los escenarios de Sprint 1 y registrar límites, configuración y resultados; no se fijan latencias ni cobertura sin línea base.

## 5. Decisiones de partida

| Decisión | Situación | Acción |
|---|---|---|
| Jest y backend | La guía requiere Jest y reporte de cobertura; Sprint 1 prevé Python/FastAPI. | Confirmar con docente si admite Jest para pruebas funcionales vía API y Pytest para reglas de negocio Python. Si exige Jest unitario del backend, evaluar TypeScript y documentar cambio mediante ADR. No cambiar tecnología todavía. |
| Datos y reglas experimentales | Umbrales y fuentes territoriales no validados. | Definir fixtures, reglas de ensayo versionadas y capas disponibles; dejar integraciones no realizadas explícitas. |
| Persistencia y eventos | El orden entre consumidores y registro de estado de alerta están pendientes. | Definir contratos y estrategia de entrega/recuperación coherentes antes de implementar. |
| Caché | No hay estrategia definitiva ni mediciones. | Evaluar con datos de prueba y documentar decisión. |
| Documentación anterior | Algunos documentos del Sprint 1 aún mencionan marketplace; el README actualizado indica boilerplate adaptado. | Corregir referencias residuales en un commit separado, sin alterar los documentos existentes en esta carpeta de entrega. |

Las decisiones adoptadas para el incremento incluyen React con MapLibre, PostgreSQL/PostGIS, Redis, Jest para WebGIS y REST, y Pytest para el backend. [Evidencias vigentes](../ESTADO-SPRINT-2.md)

## 6. Definición de terminado por SDD

- [ ] Código implementado de acuerdo con el alcance acordado y las dependencias arquitectónicas.
- [ ] Cada criterio de aceptación vinculado a su prueba y resultado; criterios diferidos justificados.
- [ ] API documentada en OpenAPI cuando corresponda; contratos de eventos verificados.
- [ ] Pruebas Jest, cobertura y evidencias exigidas por la guía registradas; pruebas adicionales según decisión tecnológica.
- [ ] Evidencias de calidad vinculadas al escenario original y al commit de implementación.
- [ ] SDD actualizado a la versión efectivamente implementada; sin resultados inventados.

## 7. Referencias del Sprint 1

- [Actores](../01-analisis-de-sistema/01-actores.md)
- [Historias](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Atributos de calidad](../01-analisis-de-sistema/04-atributos-de-calidad.md)
- [Restricciones](../01-analisis-de-sistema/05-restricciones.md)
- [ADR](../01-analisis-de-sistema/07_Desicion_Arquitectonica.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Medición](../01-analisis-de-sistema/medicion-atributos-calidad.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Componentes](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
- [README del proyecto](../README.md)

Fuente de requisitos del Sprint 2: ENTREGABLE-SPRINT-2.pdf, página 1, actividad 3 y entregables (Ing. Lizbeth Jaico Quispe, 2026-II). Las decisiones detalladas en estas SDD son propuestas de diseño, no exigencias adicionales de la guía.
