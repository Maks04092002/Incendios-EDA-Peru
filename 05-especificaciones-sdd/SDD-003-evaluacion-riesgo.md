# SDD-003 — Evaluación Experimental del Riesgo

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M3 — Evaluación Experimental del Riesgo

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU02, HU01, HU03 |
| Requisitos funcionales | RF04, RF05 (cuando existan capas integradas) |
| Atributos de calidad | AC01, AC02, AC03, AC06, AC07 |
| Escenarios de calidad | EC-REN-01, EC-ESC-01, EC-MAN-01 |
| Decisiones arquitectónicas | ADR-001, ADR-002, ADR-004 |
| Actores | Analista COEN; gestor SERFOR; brigadista (destinatario indirecto). |

**Objetivo:** Aplicar una estrategia versionada de evaluación experimental a una observación y publicar el resultado. La regla de ensayo no constituye un modelo científico validado ni una confirmación de incendio.

**Componente responsable:** Servicio de Procesamiento; consulta contexto territorial mediante puerto de solo lectura; no escribe directamente resultados en PostGIS.

## 2. Contrato funcional

- **Precondiciones:** Evento normalizado válido; estrategia y versión configuradas; capas territoriales opcionales identificadas; regla de notificación de prueba acordada.
- **Entradas:** `PuntoCalorDetectado`; atributos originales y contexto territorial disponible; configuración de estrategia y versión.
- **Salidas y poscondiciones:** `EvaluacionRiesgoCalculada` con identidad de evaluación, referencia al punto, nivel, versión y estado; `AlertaGenerada` solo si una regla experimental configurada se cumple.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. Consume y valida el evento.
2. Consulta contexto por puerto si está disponible; representa explícitamente datos faltantes.
3. Ejecuta `EvaluadorRiesgoService` con estrategia intercambiable.
4. Si no hay regla aplicable o datos suficientes, informa `NO_EVALUADO` como estado, sin asignar nivel artificial.
5. Publica evaluación y, cuando corresponda, alerta de prueba correlacionada; confirma después de completar su responsabilidad de forma recuperable.

## 4. Interfaces y diseño técnico

**API REST propuesta:** `GET /api/evaluaciones` (M4) para consultar resultados persistidos; el procesamiento es asíncrono.

**Principios y patrones aplicables:** Strategy, OCP, LSP, ISP y DIP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-003-01 | Regla configurada | una estrategia de prueba versionada y entradas con resultado esperado | se evalúa | el resultado coincide con la regla y conserva su versión |
| CA-003-02 | Datos insuficientes | falta un dato requerido por la estrategia | se evalúa | se informa NO_EVALUADO y no se genera una alerta automática |
| CA-003-03 | Contexto disponible | una capa de prueba contiene la coordenada | se consulta contexto | se devuelve la pertenencia según esa capa, indicando origen |
| CA-003-04 | Alerta experimental | una evaluación satisface una regla habilitada | se procesa | se publica AlertaGenerada con referencia a la evaluación; si no la satisface no se publica |
| CA-003-05 | Reentrega | se recibe el mismo evento con la misma versión de regla | se reprocesa | los identificadores de resultado son estables y no se crean alertas duplicadas |

## 6. Tareas técnicas

- [x] TT-003-01 — Definir contrato `IEstrategiaEvaluacionRiesgo` y `EvaluadorRiesgoService`.
- [x] TT-003-02 — Documentar reglas de ensayo y tabla de entradas/salidas sin inventar umbrales científicos.
- [ ] TT-003-03 — Implementar `IContextoTerritorial` y adaptador de lectura de capas de prueba.
- [x] TT-003-04 — Definir contratos de evaluación y alerta y política de publicación recuperable/idempotente.
- [x] TT-003-05 — Implementar consumidor con reintentos y pruebas de estrategias y límites.
- [ ] TT-003-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-003-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Pruebas unitarias de reglas de ensayo y datos faltantes; pruebas de contrato y correlación. Evidencia: versión de reglas y resultados reproducibles.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [Estrategia de riesgo](../06-implementacion/backend/app/dominio/estrategias.py) y [servicio de evaluación](../06-implementacion/backend/app/aplicacion/casos_uso.py). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | Versión de regla y alertas. El contexto meteorológico FWI se muestra como capa independiente. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
