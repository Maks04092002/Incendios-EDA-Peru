# SDD-006 — Administración del Sistema

**Sprint:** 2 · **Versión:** 0.2 · **Estado:** Implementación local verificada\
**Módulo:** M6 — Administración del Sistema

## 1. Trazabilidad y alcance

| Elemento | Referencia |
|---|---|
| Historias de usuario | HU04 |
| Requisitos funcionales | RF09 |
| Atributos de calidad | AC04, AC05, AC06 |
| Escenarios de calidad | EC-SEG-01, EC-DIS-01, EC-MAN-01 |
| Decisiones arquitectónicas | ADR-004 |
| Actores | Administrador del Sistema; usuarios autorizados. |

**Objetivo:** Controlar el acceso y administrar usuarios, roles y parámetros operativos de la demostración, registrando acciones relevantes. Definir permisos explícitos y no exponer secretos.

**Componente responsable:** API de Administración; acceso mediante puertos de usuarios, configuración y auditoría; persistencia de datos administrativos.

## 2. Contrato funcional

- **Precondiciones:** Usuario administrador de prueba inicial creado de forma segura; roles y permisos definidos; almacenamiento y configuración disponibles.
- **Entradas:** Credenciales de prueba, token de acceso, datos de usuario/rol y parámetros permitidos; identificador del operador.
- **Salidas y poscondiciones:** Respuestas de autenticación y operaciones autorizadas; registros de auditoría; estado de salud sin secretos.
- **Dependencias:** ver componente responsable y flujo de eventos del Sprint 1.

## 3. Flujo principal y reglas de negocio

1. Valida credenciales y emite token de acceso según el diseño JWT del Sprint 1.
2. Comprueba vigencia del token y permisos para cada operación protegida.
3. Valida cambios de usuarios, roles y parámetros contra reglas explícitas.
4. Guarda los cambios autorizados y registra actor, acción, fecha y resultado sin incluir contraseñas ni tokens.
5. Expone estado de salud básico y devuelve errores de autenticación/autorización documentados.

## 4. Interfaces y diseño técnico

**API REST propuesta:** Propuestas: `POST /api/auth/login`, `GET /api/admin/usuarios`, `POST /api/admin/usuarios`, `PATCH /api/admin/usuarios/{id}`, `GET /api/admin/configuracion`, `PATCH /api/admin/configuracion`, `GET /api/health`.

**Principios y patrones aplicables:** Repository, SRP, ISP y DIP.

Organizar dominio, aplicación, puertos, adaptadores de entrada/salida e infraestructura de modo que el dominio no dependa del framework ni del broker o base de datos. Las rutas, tipos concretos y configuraciones se consolidarán durante la implementación y se documentarán en OpenAPI cuando existan.

## 5. Criterios de aceptación

Todos son comprobables y se encuentran pendientes de ejecución. Se expresan en formato Dado / Cuando / Entonces.

| ID | Caso | Dado | Cuando | Entonces |
|---|---|---|---|---|
| CA-006-01 | Autenticación | un usuario de prueba válido | inicia sesión | recibe un token con vigencia configurada sin exponer su contraseña |
| CA-006-02 | Credencial inválida | la contraseña no coincide | intenta iniciar sesión | recibe 401 y no obtiene token |
| CA-006-03 | Autorización | un usuario sin rol administrativo posee un token válido | intenta modificar usuarios o parámetros | recibe 403 y no cambia los datos |
| CA-006-04 | Operación permitida | un administrador autenticado realiza un cambio válido | se procesa | se guarda el cambio y existe evidencia de auditoría |
| CA-006-05 | Token inválido | un token está vencido o es inválido | se accede a una ruta protegida | recibe 401 y no se ejecuta la operación |
| CA-006-06 | Entrada inválida | un administrador envía un parámetro fuera de la política | se valida | se rechaza con 4xx y se mantiene el valor anterior |

## 6. Tareas técnicas

- [x] TT-006-01 — Definir matriz de roles y permisos mínimos vinculados a HU04.
- [x] TT-006-02 — Implementar modelos, puertos y repositorios de usuarios, roles, configuración y auditoría.
- [x] TT-006-03 — Implementar autenticación JWT, hash de contraseña y validación de autorización.
- [x] TT-006-04 — Implementar endpoints protegidos, validación de entrada y auditoría sin secretos.
- [x] TT-006-05 — Probar rutas sensibles, tokens, permisos y errores; documentar variables de entorno.
- [ ] TT-006-06 — Implementar y ejecutar pruebas vinculadas a cada criterio; registrar ruta de prueba, resultado, evidencia y commit.
- [x] TT-006-07 — Actualizar esta especificación para que refleje el alcance realmente implementado.

## 7. Plan de validación y evidencias

Jest para verificar reglas observables de autorización vía API y pruebas de dominio según lenguaje; evidencias de 401/403, auditoría y cobertura. No usar datos personales reales.

Jest cubre el WebGIS y los contratos REST. Pytest cubre las reglas de dominio y la integración Python. La [matriz de pruebas](../08-pruebas/MATRIZ-DE-PRUEBAS.md) conserva la evidencia y los criterios pendientes.

| Elemento de evidencia | Estado actual |
|---|---|
| Código y commit | [Autenticación JWT](../06-implementacion/backend/app/infraestructura/seguridad.py) y [rutas administrativas](../06-implementacion/backend/app/adaptadores/api.py). [Estado de la revisión](../ESTADO-SPRINT-2.md). |
| Pruebas automatizadas y resultados | Acceso por rol, vencimiento del JWT, validación CORS y auditoría. |
| Evidencias de calidad | [Matriz de validación](../09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). |

## 8. Referencias internas

- [Historias de usuario](../01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](../01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Escenarios de calidad](../01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
- [Componentes arquitectónicos](../02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Estilo arquitectónico](../02-arquitectura-de-software/estilo-arquitectonico.md)
- [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
