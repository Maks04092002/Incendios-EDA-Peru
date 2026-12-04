# SDD-005 — Gestión de Alertas

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M5 — Gestión de Alertas

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU02 |
| Requisitos funcionales | RF08; depende de RF04 y RF06 |
| Atributos de calidad | AC03, AC04, AC05, AC07, AC08 |
| Escenarios de calidad | EC-FIA-01, EC-DIS-01, EC-INT-01, EC-USA-01 |
| Decisiones arquitectónicas | ADR-001, ADR-004 |
| Actores | Brigadista / Bombero Forestal; administrador. |

**Objetivo:** Procesar alertas experimentales y registrar el estado de notificación, inicialmente mediante un canal controlado de demostración. No enviar mensajes a autoridades ni contactos reales durante las pruebas.

**Componente responsable:** Servicio de Alertas; consume `AlertaGenerada`; M2 conserva el evento y el estado conforme al diseño de persistencia acordado.

## 2. Contrato funcional

- **Precondiciones:** Regla experimental habilitada; evento correlacionado; canal de prueba configurado; política de reintentos e identidad de notificación definida.
- **Entradas:** `AlertaGenerada` con identificadores de alerta, evaluación y punto, nivel experimental, fecha y regla aplicada; destino de prueba autorizado.
- **Salidas y poscondiciones:** Notificación de prueba con ubicación reportada, estado experimental y trazabilidad; estado de entrega consultable sin confundir solicitud con entrega efectiva.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. Consume y valida la alerta; identifica si ya se procesó la notificación.
2. Genera el mensaje de prueba con referencia al punto y advertencia de carácter experimental.
3. Usa el puerto de notificación y un adaptador de prueba; registra resultado y correlación.
4. Coordina el registro del estado mediante el mecanismo de persistencia acordado con M2; no presume un nuevo contrato de evento aprobado.
5. Reintenta fallos recuperables con límite; conserva estado pendiente o fallido cuando no hay confirmación.

## 4. Interfaces y diseño técnico

**API REST propuesta:** `GET /api/alertas` (consulta autorizada); envío por consumidor asíncrono, no por GET.

**Principios y patrones aplicables:** Adapter, Publish/Subscribe, SRP y DIP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-005-01 | Alerta válida | un evento válido y un canal simulado habilitado | se consume | se registra una solicitud de notificación de prueba con identificación y estado |
| CA-005-02 | Alerta repetida | el mismo ID ya se notificó en el canal de prueba | se reentrega | no se registra una segunda notificación exitosa por el mismo destino |
| CA-005-03 | Canal no disponible | el adaptador simulado devuelve error | se intenta notificar | se registra el fallo o pendiente y no se declara entregada |
| CA-005-04 | Mensaje | la alerta está asociada a una observación | se consulta el mensaje | se incluyen coordenadas reportadas, fecha, nivel experimental y advertencia |
| CA-005-05 | Consulta | existen alertas persistidas | un usuario autorizado las consulta | se muestran el estado y referencias correctas |

## 6. Tareas técnicas

- [x] TT-005-01 — Definir puerto de notificación, adaptador simulado y estado de entrega.
- [x] TT-005-02 — Implementar consumidor `AlertaGenerada` y control de duplicados por alerta/destino.
- [x] TT-005-03 — Coordinar con M2 persistencia del estado; documentar decisión de contrato si cambia.
- [ ] TT-005-04 — Implementar reintentos acotados, logs correlacionados y manejo de confirmaciones ambiguas.
- [x] TT-005-05 — Implementar consulta de alertas y documentar alcance del canal simulado.
- [ ] TT-005-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-005-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Pruebas de adaptador simulado, reentregas y fallos; evidencia de estados y registros. Integración externa real queda condicionada a proveedor, autorización y alcance.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [Casos de uso EDA](../06-implementacion/backend/app/aplicacion/casos_uso.py) y [notificador simulado](../06-implementacion/backend/app/adaptadores/notificacion.py). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | Alertas demo y de revisión en panel. La evidencia de interrupción corresponde al consumidor de persistencia. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
