# SDD-004 — Monitoreo Geoespacial

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M4 — Monitoreo Geoespacial

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU01, HU03, HU05 |
| Requisitos funcionales | RF05, RF07, RF10; depende de RF06 |
| Atributos de calidad | AC01, AC05, AC07, AC08 |
| Escenarios de calidad | EC-REN-01, EC-SEG-01, EC-USA-01 |
| Decisiones arquitectónicas | ADR-003, ADR-004 |
| Actores | Analista COEN; gestor SERFOR; analista INDECI. |

**Objetivo:** Visualizar puntos de calor y evaluaciones registrados en un mapa del Perú; permitir consulta histórica, filtros y exportación de los datos disponibles. Mostrar explícitamente su naturaleza experimental.

**Componente responsable:** API de consulta y WebGIS; utiliza repositorio de lectura, no publica eventos de dominio para consultas.

## 2. Contrato funcional

- **Precondiciones:** API REST disponible; base de datos con datos de prueba; cliente WebGIS; capas territoriales solo si se han integrado.
- **Entradas:** Filtros de intervalo, extensión geográfica o región disponible, fuente, paginación; identificador de punto; petición de exportación.
- **Salidas y poscondiciones:** Listado paginado, detalle, marcadores geográficos, información de evaluación disponible y archivo de exportación según filtros.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. El usuario solicita datos y la API valida filtros, límites y permisos aplicables.
2. El caso de uso consulta el repositorio de lectura con paginación y consultas parametrizadas.
3. El WebGIS representa las coordenadas y muestra fecha, fuente y estado experimental.
4. Cuando existan capas integradas permite superponerlas; si no, indica no disponible.
5. El usuario filtra y exporta resultados históricos coherentes; se muestra vacío o error si corresponde.

## 4. Interfaces y diseño técnico

**API REST propuesta:** Propuestas: `GET /api/puntos-calor`, `GET /api/puntos-calor/{id}`, `GET /api/evaluaciones`, `GET /api/puntos-calor/exportar`. Registrar ruta estática antes de la dinámica cuando corresponda.

**Principios y patrones aplicables:** Repository, SRP, ISP, DIP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-004-01 | Mapa | existen puntos de prueba con coordenadas conocidas | se abre el WebGIS | se representan en sus ubicaciones reportadas y con fecha/fuente |
| CA-004-02 | Filtro | existen registros dentro y fuera de un intervalo | se aplica el filtro | solo se muestran y listan los registros dentro del intervalo definido |
| CA-004-03 | Detalle y ausencia | se solicita un ID existente o inexistente | la API consulta | responde 200 con detalle o 404 si no existe |
| CA-004-04 | Exportación | un filtro produce un conjunto de registros conocido | se solicita exportar | el archivo contiene ese conjunto y sus campos documentados |
| CA-004-05 | Entrada inválida | se envía un intervalo invertido o paginación fuera de límites | se valida | se responde error 4xx documentado sin consultar de forma insegura |
| CA-004-06 | Capas | no existe una capa territorial integrada | se solicita su visualización | se informa que no está disponible sin inventar pertenencia |

## 6. Tareas técnicas

- [x] TT-004-01 — Implementar `ConsultarPuntosCalorUseCase` y puerto de lectura con filtros.
- [x] TT-004-02 — Implementar endpoints REST, esquemas de entrada/salida y OpenAPI.
- [x] TT-004-03 — Crear cliente WebGIS con React/MapLibre según ADR-06-01, estados de carga, vacío y error.
- [x] TT-004-04 — Implementar exportación CSV de datos disponibles y validar permisos aplicables.
- [x] TT-004-05 — Definir prueba de índices y caché para consultas frecuentes; medir coherencia de resultados y vigencia de datos.
- [ ] TT-004-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-004-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Pruebas REST y contrato, pruebas de filtros/exportación y tareas de usuario; evidencia del mapa, Swagger, resultados y tiempos.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [WebGIS React/MapLibre](../06-implementacion/frontend/src/Mapa.jsx) y [ADR cartográfico](../06-implementacion/ADR-06-01-visualizacion.md). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | Mapa, filtros, exportación, estados de interfaz y API. La usabilidad con participantes queda pendiente. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
