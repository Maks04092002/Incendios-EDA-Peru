# Incendios EDA Perú — Boilerplate del Sprint 1

Esqueleto académico adaptado al proyecto de monitoreo de puntos de calor satelitales y generación de alertas de riesgo de incendios forestales en el Perú. Conserva Angular y TypeScript del boilerplate original exclusivamente como demostración de separación de capas. No sustituye la arquitectura tecnológica propuesta (Python/FastAPI, RabbitMQ, PostgreSQL/PostGIS y React/Leaflet).

## Estructura

```text
src/app/
├── aplicacion/       # Casos de uso y alcance de administración
├── dominio/          # Modelos, eventos y contratos independientes
├── infraestructura/ # Adaptadores de ensayo y composición
├── presentacion/    # Componentes de monitoreo y alertas
├── pruebas/         # Pruebas TypeScript independientes de Angular
├── app.component.ts
└── app.config.ts
```

| Módulo | Representación en el esqueleto |
|---|---|
| M1 Gestión de Datos Satelitales | Fuente ficticia y caso de uso de ingesta |
| M2 Gestión de Puntos de Calor | Modelo y repositorio en memoria |
| M3 Evaluación Experimental del Riesgo | Contrato Strategy y resultado NO_EVALUADO |
| M4 Monitoreo Geoespacial | Consulta local y tabla de datos; mapa pendiente |
| M5 Gestión de Alertas | Contrato y adaptador local de ensayo; sin alertas automáticas |
| M6 Administración del Sistema | Alcance declarado; sin autenticación ni permisos implementados |

## Flujo de demostración

La fuente local publica `PuntoCalorDetectado`. Dos suscriptores independientes registran y procesan la observación. Se publica `EvaluacionRiesgoCalculada` con el estado `NO_EVALUADO` (sin reglas validadas). El contrato `AlertaGenerada` está disponible solo para pruebas explícitas. No se emiten notificaciones externas. El broker en memoria invoca suscriptores en orden y espera sus promesas; no reproduce las garantías de un broker distribuido. No hay persistencia durable.

Patrones ilustrados: Adapter, Strategy, Repository y Publish/Subscribe. Los casos de uso dependen de contratos; `composicion-demo.ts` conecta los adaptadores. Los datos son inventados y no indican incendios confirmados ni riesgo real.

## Ejecutar en Visual Studio Code

Abrir la carpeta que contiene `package.json` (la segunda carpeta `boilerplate-main`). Usar Node.js 22 y npm.

```powershell
npm ci
npm start
```

Abrir `http://localhost:4200`. Pulsar **Cargar ejemplo local**. Para las pruebas independientes:

```powershell
npm run pruebas
```

Para comprobar el build Angular después de instalar dependencias:

```powershell
npm run build
```

## Límites

No se conecta a NASA FIRMS, RabbitMQ, PostgreSQL/PostGIS ni canales de notificación reales. No se implementa WebGIS, seguridad, reglas de riesgo ni despliegue. Estos aspectos están pendientes de los requisitos y decisiones de los siguientes sprints. La carpeta es un ejemplo académico del Sprint 1, no un sistema operativo de alertas. No se modificaron los documentos externos a este boilerplate.
