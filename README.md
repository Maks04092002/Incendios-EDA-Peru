# Incendios EDA Perú

**Proyecto:** Diseño, implementación y despliegue de una arquitectura de software orientada a eventos para el monitoreo de puntos de calor satelitales y generación de alertas de riesgo de incendios forestales en el Perú.

**Estado:** Sprint 2 en desarrollo — incremento 06 funcional en entorno local; validación distribuida y despliegue pendientes.

**Curso:** Arquitectura de Software (IS-488)  
**Institución:** Universidad Nacional de San Cristóbal de Huamanga (UNSCH)

## Objetivo

Diseñar una arquitectura orientada a eventos para recibir observaciones de
puntos de calor satelitales, evaluarlas experimentalmente y apoyar el
monitoreo geoespacial y la distribución de alertas. Una observación de punto
de calor no se interpreta como confirmación de incendio.

## Alcance del Sprint 1

- Definición de actores, historias y requisitos.
- Separación de seis módulos funcionales.
- Diseño propuesto EDA, Clean Architecture y arquitectura hexagonal.
- Vistas C4 editables en Mermaid.
- Boilerplate Angular y TypeScript adaptado al dominio de incendios forestales,
  con casos de uso, modelos, contratos de eventos, adaptadores simulados y
  pruebas independientes de dominio.

El Sprint 1 es la línea base histórica. El incremento 06 incorpora servicios Python/FastAPI, PostgreSQL/PostGIS y WebGIS React/MapLibre. NASA FIRMS real y RabbitMQ distribuido siguen pendientes de verificación.

## Estilo arquitectónico y módulos funcionales

La **Arquitectura Orientada a Eventos (EDA)** es el estilo principal. La
comunicación entre productores y consumidores se realiza mediante un broker de eventos local en el incremento 06; RabbitMQ es el broker objetivo, todavía no validado, mientras que las consultas del WebGIS y la administración usan una
API REST síncrona. Microservicios, arquitectura en capas, Clean Architecture y
arquitectura hexagonal son enfoques complementarios; SOLID y los patrones son
principios de diseño interno, no estilos arquitectónicos.

La vista modular y el flujo de eventos se encuentran en
[«Vista modular y flujo de eventos – EDA»](02-arquitectura-de-software/estilo-arquitectonico.md).

1. **Gestión de Datos Satelitales:** incorporación, adaptación y validación de observaciones.
2. **Gestión de Puntos de Calor:** registro, consulta y conservación de observaciones.
3. **Evaluación Experimental del Riesgo:** aplicación de reglas versionadas y pendientes de validación.
4. **Monitoreo Geoespacial:** consulta y visualización territorial.
5. **Gestión de Alertas:** generación y distribución de notificaciones configuradas.
6. **Administración del Sistema:** usuarios, permisos, parámetros y auditoría.

RabbitMQ, PostgreSQL, PostGIS y FastAPI son infraestructura o tecnologías,
no módulos funcionales. Los microservicios son una posible división de
implementación.

## Sprint 2 — implementación incremental

| Área | Tecnología | Estado del incremento 06 |
|---|---|---|
| Fuente | CSV demo / NASA FIRMS | Demo verificada; adaptador real pendiente de prueba |
| Backend | Python + FastAPI | Ejecutado localmente |
| Eventos | Broker local / RabbitMQ | Publicación local verificada; RabbitMQ pendiente |
| Datos | PostgreSQL 16 + PostGIS 3.7 | Conexión y consulta verificadas |
| WebGIS | React + MapLibre GL JS | Visualización local reportada; NASA GIBS / OpenStreetMap |
| API | OpenAPI / Swagger, JWT | Salud, autenticación, ingesta y consulta verificadas |
| Pruebas | Pytest, Jest, k6 | Pytest final pendiente de evidencias; Jest y k6 pendientes |

- [05 — Especificaciones SDD](05-especificaciones-sdd/README.md)
- [06 — Implementación y ejecución local](06-implementacion/README.md)
- [Trazabilidad](06-implementacion/TRAZABILIDAD.md)
- [ADR: sustitución de Leaflet por MapLibre](06-implementacion/ADR-06-01-visualizacion.md)
- [Cierre y evidencias del incremento 06](06-implementacion/CIERRE-06.md)
- 07 — Infraestructura, 08 — Pruebas y 09 — Validación: pendientes de desarrollo.

### Ejecución local del incremento 06

| Servicio | Dirección |
|---|---|
| PostgreSQL/PostGIS | 127.0.0.1:5434 (5432 dentro del contenedor) |
| Swagger | http://127.0.0.1:8001/docs |
| WebGIS | http://127.0.0.1:5173 |

Consultar el README del apartado 06 para configurar variables privadas y arrancar los servicios. El mapa de Blue Marble es de referencia; la consulta periódica no implica adquisición o predicción en tiempo real. La evaluación es experimental y no confirma incendios ni sustituye sistemas oficiales de emergencia.

## Documentación

### Análisis del sistema

- [Actores](01-analisis-de-sistema/01-actores.md)
- [Historias de usuario](01-analisis-de-sistema/02-historias-del-usuario.md)
- [Requisitos funcionales](01-analisis-de-sistema/03-requisitos-funcionales.md)
- [Atributos de calidad](01-analisis-de-sistema/04-atributos-de-calidad.md)
- [Medición de atributos de calidad](01-analisis-de-sistema/medicion-atributos-calidad.md)
- [Restricciones](01-analisis-de-sistema/05-restricciones.md)
- [Drivers arquitectónicos](01-analisis-de-sistema/06-driver-arquitectónicos.md)
- [Decisiones arquitectónicas](01-analisis-de-sistema/07_Desicion_Arquitectonica.md)
- [Escenarios de calidad](01-analisis-de-sistema/08-escenarios-atributos-calidad.md)

### Arquitectura y diseño

- [Arquitectura inicial en capas](02-arquitectura-de-software/arquitectura-inicial.md)
- [Estilo arquitectónico](02-arquitectura-de-software/estilo-arquitectonico.md)
- [Componentes y módulos](02-arquitectura-de-software/componentes-arquitectonicos.md)
- [Diseño interno](03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md)
- [Principios SOLID](03-diseño-de-software/diseño-interno/principios-de-diseño.md)
- [Patrones](03-diseño-de-software/diseño-interno/patrones-de-diseño.md)

### Modelo C4

- [C1 — Contexto](04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md)
- [C2 — Contenedores](04-modelo-c4/Nivel2-DiagramadeContenedores.md)
- [C3 — Componentes](04-modelo-c4/Nivel3-Diagrama-de-Componentes.md)
- [C4 — Código](04-modelo-c4/Nivel4-DiagramadeCodigo.md)
- [Vista dinámica — Secuencia](04-modelo-c4/Vista-Dinamica-Secuencia.md)

## Boilerplate del Sprint 1

El [boilerplate adaptado](boilerplate-main/boilerplate-main) utiliza Angular y
TypeScript para ilustrar la separación de responsabilidades y los patrones de
diseño del proyecto. No reemplaza la arquitectura tecnológica propuesta.

```text
Incendios-EDA-Peru/
├── 01-analisis-de-sistema/
├── 02-arquitectura-de-software/
├── 03-diseño-de-software/
├── 04-modelo-c4/
├── boilerplate-main/
│   └── boilerplate-main/
│       └── src/app/
│           ├── aplicacion/
│           ├── dominio/
│           ├── infraestructura/
│           ├── presentacion/
│           └── pruebas/
├── imagen/
├── README.md
└── REVISION_ARQUITECTURA.md
```

| Módulo | Alcance de la demostración local |
| :--- | :--- |
| M1. Gestión de Datos Satelitales | Fuente ficticia y caso de uso de ingesta. |
| M2. Gestión de Puntos de Calor | Registro y consulta mediante repositorio en memoria. |
| M3. Evaluación Experimental del Riesgo | Estrategia de ensayo con resultado `NO_EVALUADO`. |
| M4. Monitoreo Geoespacial | Consulta y tabla local; mapa pendiente. |
| M5. Gestión de Alertas | Contrato y notificador simulado; sin notificaciones externas. |
| M6. Administración del Sistema | Alcance declarado; autenticación y permisos pendientes. |

El ejemplo publica `PuntoCalorDetectado` en un broker en memoria. Los
suscriptores registran y procesan la observación; la evaluación publica
`EvaluacionRiesgoCalculada` con estado `NO_EVALUADO`. El contrato
`AlertaGenerada` se utiliza únicamente en pruebas explícitas. No existen
reglas de riesgo validadas, persistencia durable ni alertas reales.

### Ejecución local en Visual Studio Code

Requisitos: Node.js 22 y npm. Desde la raíz del repositorio, ejecutar en
PowerShell:

```powershell
cd boilerplate-main/boilerplate-main
npm ci
npm start
```

Abrir http://localhost:4200 y seleccionar **Cargar ejemplo local**.
Para ejecutar las pruebas independientes y verificar la compilación Angular,
utilizar otra terminal en la misma carpeta:

```powershell
npm run pruebas
npm run build
```

La compilación completa de Angular y la ejecución en el navegador quedan
pendientes de verificación en el entorno local con las dependencias instaladas.
Consultar el [README del boilerplate](boilerplate-main/boilerplate-main/README.md)
para más detalles sobre la demostración y sus límites.

## Pendientes para completar el Sprint 2

1. Validar las reglas experimentales con datos y criterios del dominio.
2. Consolidar los contratos de eventos para la integración real, incluyendo
   versionado, idempotencia y reintentos.
3. Validar RabbitMQ real, NASA FIRMS y caché; completar las capacidades pendientes de los módulos.
4. Incorporar pruebas de contrato, integración y mediciones separadas de
   observación, procesamiento y notificación.

Los archivos de `imagen/` se conservan en su ubicación original como referencias históricas; los diagramas Mermaid de los documentos son las vistas vigentes. Las imágenes anteriores pueden mostrar relaciones o tecnologías no seleccionadas.

Para el detalle de la auditoría inicial, consultar
[REVISION_ARQUITECTURA.md](REVISION_ARQUITECTURA.md). Este documento conserva
hallazgos anteriores a la adaptación del boilerplate; sus referencias al
marketplace describen el estado previo, no el código actualizado.

Las decisiones de Sprint 1 son la línea base; el incremento 06 registra los cambios de implementación. La validación final debe incluir Jest, cobertura y escenarios de calidad según la guía del Sprint 2.
