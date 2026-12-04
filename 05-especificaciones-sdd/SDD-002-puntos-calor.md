# SDD-002 — Gestión de Puntos de Calor

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M2 — Gestión de Puntos de Calor

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU01, HU05, HU06 |
| Requisitos funcionales | RF06, RF10 (consulta y conservación compartidas con M4) |
| Atributos de calidad | AC01, AC02, AC03, AC04, AC06 |
| Escenarios de calidad | EC-REN-01, EC-ESC-01, EC-FIA-01, EC-DIS-01 |
| Decisiones arquitectónicas | ADR-001, ADR-003, ADR-004 |
| Actores | Responsable de datos; analista INDECI; analista COEN. |

**Objetivo:** Conservar observaciones, evaluaciones y alertas correlacionadas, evitando duplicados ante reentregas; ofrecer lectura histórica a la API de consulta.

**Componente responsable:** Servicio de Persistencia Geoespacial y repositorio; depende de RabbitMQ y PostgreSQL/PostGIS.

## 2. Contrato funcional

- **Precondiciones:** Esquemas de eventos definidos; tablas, restricciones de unicidad e índices disponibles; cola de persistencia configurada.
- **Entradas:** `PuntoCalorDetectado`, `EvaluacionRiesgoCalculada` y `AlertaGenerada`; identificadores y correlación; criterios de consulta.
- **Salidas y poscondiciones:** Registros persistidos y consultables; confirmación del mensaje tras almacenamiento durable o deduplicación comprobada.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. Consume los eventos de las suscripciones de persistencia.
2. Valida versión e identidad; almacena coordenadas y fecha de observación con tipos espaciales y temporales.
3. Registra evaluación o alerta por su identidad y referencia al punto; si llega antes del punto, conserva de forma durable una correlación pendiente o reintenta con política definida.
4. Aplica restricción única e idempotencia dentro de transacción.
5. Confirma la entrega solo tras guardar de forma durable o reconocer el duplicado; registra errores y recuperación.

## 4. Interfaces y diseño técnico

**API REST propuesta:** `GET /api/puntos-calor` y `GET /api/puntos-calor/{id}` se exponen desde la API de consulta (M4); no desde el consumidor.

**Principios y patrones aplicables:** Repository, SRP, DIP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-002-01 | Persistencia | un evento de observación válido | el consumidor lo procesa | existe un registro con sus campos y geometría |
| CA-002-02 | Duplicado | el mismo evento ya fue procesado | se reentrega | existe un solo registro por identidad de negocio |
| CA-002-03 | Orden diferente | la evaluación llega antes del punto | se procesa y luego llega la observación | la evaluación queda finalmente correlacionada sin perderse ni crear un punto ficticio |
| CA-002-04 | Fallo de base de datos | la conexión se interrumpe antes del commit | se consume un evento | no se confirma como procesado y se recupera conforme a política al restablecerse |
| CA-002-05 | Histórico | hay registros conocidos de distintas fechas | la API consulta un intervalo | se recuperan solo los registros correspondientes |

## 6. Tareas técnicas

- [x] TT-002-01 — Diseñar migraciones, llaves, restricciones únicas e índices espaciales y temporales.
- [x] TT-002-02 — Implementar `IPuntoCalorRepository` y adaptador PostGIS; separar escritura y consultas.
- [x] TT-002-03 — Configurar consumidor de persistencia y transacciones con idempotencia.
- [x] TT-002-04 — Definir mecanismo durable para orden distinto, reintentos y mensajes no recuperables.
- [x] TT-002-05 — Preparar datos de prueba y consultas paginadas; medir integridad y comportamiento SQL.
- [ ] TT-002-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-002-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Pruebas de integración con base real de pruebas y broker; consultas SQL de unicidad, logs de ACK y evidencia de recuperación.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [Repositorio PostGIS](../06-implementacion/backend/app/infraestructura/postgres_repo.py). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | Persistencia, deduplicación, filtros y correlación fuera de orden. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
