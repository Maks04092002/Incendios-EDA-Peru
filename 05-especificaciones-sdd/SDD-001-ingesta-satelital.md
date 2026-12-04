# SDD-001 — Gestión de Datos Satelitales

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M1 — Gestión de Datos Satelitales

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU06 |
| Requisitos funcionales | RF01, RF02, RF03 |
| Atributos de calidad | AC03, AC05, AC07 |
| Escenarios de calidad | EC-FIA-01, EC-INT-01 |
| Decisiones arquitectónicas | ADR-001, ADR-002, ADR-004 |
| Actores | Responsable de datos; administrador (operación autorizada). |

**Objetivo:** Obtener observaciones de NASA FIRMS, normalizar los campos disponibles y publicar únicamente observaciones válidas. El origen y los valores originales se conservan; no se interpretan como incendios confirmados.

**Componente responsable:** Servicio de Ingesta Satelital; depende de NASA FIRMS y RabbitMQ.

## 2. Contrato funcional

- **Precondiciones:** Configuración de fuente y acceso válida; broker disponible; adaptador con contrato definido. Para pruebas, usar respuestas locales de ejemplo sin claves reales.
- **Entradas:** Fuente CSV o JSON según producto; coordenadas, fecha de adquisición, fuente, identificador estable y atributos disponibles (p. ej. temperatura de brillo y confianza original).
- **Salidas y poscondiciones:** Evento `PuntoCalorDetectado` por observación aceptada; reporte de aceptados/rechazados y errores de publicación trazables.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. El adaptador solicita datos de la fuente configurada (o fixture local).
2. Normaliza campos y unidades documentados para el producto, preserva confianza original y fecha de adquisición.
3. Valida latitud, longitud, campos requeridos y tipos; separa inválidos con motivo.
4. Asigna identificador determinista según fuente/producto y campos de identidad acordados; publica el evento con versión y correlación.
5. Registra resultado de publicación; si falla, no declara entrega exitosa y aplica reintento acotado.

## 4. Interfaces y diseño técnico

**API REST propuesta:** Propuesta opcional: `POST /api/ingesta` (202 si se acepta la solicitud; no significa persistencia completa). La ingesta programada puede funcionar sin endpoint.

**Principios y patrones aplicables:** Adapter, Publish/Subscribe, DIP y SRP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-001-01 | Observación válida | se recibe un registro de prueba válido | se ejecuta la ingesta | se obtiene un evento conforme con coordenadas, fecha y fuente del registro |
| CA-001-02 | Coordenadas inválidas | latitud 91 o longitud 181 | se valida la observación | se rechaza con motivo y no se publica |
| CA-001-03 | Dato obligatorio ausente | falta fecha o fuente | se normaliza el registro | se rechaza sin inventar valores |
| CA-001-04 | Fallo del broker | el broker no está disponible | se intenta publicar | el error es trazable y no se informa éxito; se aplica la política de reintentos |
| CA-001-05 | Contrato y repetición | se procesa dos veces el mismo registro | se normaliza | se conserva la misma identidad de observación; M2 controla duplicados |

## 6. Tareas técnicas

- [x] TT-001-01 — Definir DTO, modelo y validador; especificar identidad y campos opcionales por producto.
- [x] TT-001-02 — Implementar puerto de fuente y `NASAFirmsAdapter`, con fixture reproducible.
- [x] TT-001-03 — Definir esquema versionado de `PuntoCalorDetectado` y puerto `IEventPublisher`.
- [x] TT-001-04 — Implementar productor RabbitMQ con confirmación de publicación, manejo de errores y configuración segura.
- [x] TT-001-05 — Implementar activación programada o solicitud protegida; documentar ejecución y logs.
- [ ] TT-001-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-001-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Pruebas de normalización, límites de coordenadas, contrato y fallo de publicación. Evidencias: fixtures, logs correlacionados y captura del broker.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [Adaptadores de ingesta](../06-implementacion/backend/app/adaptadores/fuentes.py) y [vigilancia programada](../06-implementacion/backend/app/infraestructura/vigilancia.py). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | NASA FIRMS, rechazo por fila de SERFOR, publicación y reentrega. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
