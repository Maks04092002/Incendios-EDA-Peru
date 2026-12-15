# Informe final de Incendios EDA Perú

**Universidad Nacional de San Cristóbal de Huamanga (UNSCH)**

**Estudiante:** Maks Brayan Tanta Chala

**Docente:** Ing. Richard Zapata Casaverde

**Fecha de verificación del despliegue:** 15 de diciembre de 2026

Incendios EDA Perú integra observaciones satelitales, información meteorológica y contexto territorial en un panel geoespacial. El frontend está publicado con dominio propio y el backend opera en una máquina virtual de Azure.

**Sistema en producción:** [incendiosedaperu.dev](https://incendiosedaperu.dev/)

**Repositorio de entrega:** [Incendios-EDA-Peru, rama principal](https://github.com/Maks04092002/Incendios-EDA-Peru/tree/main)

## 1. Problema, objetivo y alcance

Los equipos de vigilancia forestal pueden necesitar consultar varios portales para comparar focos de calor, condiciones meteorológicas y antecedentes territoriales. El proyecto reúne esas consultas en un mismo panel. Su objetivo es facilitar la revisión de observaciones y la priorización de casos que requieren atención.

El sistema integra observaciones de SERFOR y NASA FIRMS y consulta el boletín de peligro meteorológico de SENAMHI. Permite filtrar por fuente y fecha, explorar el mapa, revisar el estado de las fuentes, exportar los datos en CSV y gestionar usuarios y alertas según el rol. El administrador gestiona cuentas y el analista consulta y exporta observaciones.

La aplicación está dirigida a analistas de vigilancia forestal y equipos regionales de gestión del riesgo. Los focos satelitales son señales que requieren verificación en campo. La evaluación de riesgo apoya la revisión y su uso operativo queda por evaluar con los equipos destinatarios.

[Requisitos del sistema](01-analisis-de-sistema/03-requisitos-funcionales.md) · [Especificaciones SDD](05-especificaciones-sdd/README.md)

## 2. Arquitectura e implementación

| Componente | Responsabilidad |
| --- | --- |
| React, Vite y MapLibre | Presentan el mapa, los filtros y el panel de vigilancia. Consultan la API REST. |
| FastAPI y adaptadores | Autentican sesiones con JWT, aplican permisos por rol y normalizan los datos de las fuentes. |
| RabbitMQ y tres consumidores | Transportan eventos para persistencia, evaluación de riesgo y generación de alertas. |
| PostgreSQL/PostGIS y Redis | Conservan las observaciones y geometrías. Redis reutiliza temporalmente resultados de consultas repetidas. |

En el flujo principal, el adaptador normaliza una observación y publica el evento. Los consumidores guardan el foco, lo evalúan y generan una alerta cuando se cumplen las reglas. El panel consulta los resultados en la API. La estructura del backend separa dominio, casos de uso, adaptadores e infraestructura. Los seis módulos se documentan con SDD y su relación con los componentes puede seguirse en el modelo C4.

El código, los flujos de CI, los scripts de despliegue y las migraciones SQL se versionan en GitHub. Las migraciones permiten recrear el esquema de la base de datos.

[Modelo C4](04-modelo-c4/) · [Contrato OpenAPI](06-implementacion/openapi.json) · [Migraciones SQL](06-implementacion/backend/app/infraestructura/migraciones/)

## 3. Pruebas y atributos de calidad

| Comprobación | Resultados y alcance |
| --- | --- |
| Pruebas unitarias e integración | CI aprobó 106 pruebas Pytest con 77 % de cobertura del backend y la suite Jest con una API aislada. La cobertura local de sentencias del frontend fue 70,36 %. |
| Prueba de extremo a extremo | Playwright en Chromium verificó inicio de sesión, consulta de observaciones, descarga CSV y cierre de sesión. |
| Integración con RabbitMQ | El ensayo de Docker Compose arrancó tres consumidores y verificó cuatro focos de demostración con al menos una evaluación persistida. |
| Caché Redis | En 30 lecturas por modalidad, la media pasó de 123,395 a 80,624 ms (−34,66 %) y el p95 de 159,511 a 112,767 ms (−29,30 %). La medición corresponde al entorno local. |
| Carga k6 y PostGIS | Pasaron etapas de 1, 10 y 50 usuarios virtuales en CI. Se consultaron páginas de 100 observaciones sobre 5.000 puntos sintéticos y se guardaron los planes de ejecución SQL. |

[Cobertura y Playwright en CI](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924) · [Ensayo del servidor](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49469450414) · [Medición de Redis](07-infraestructura/RESULTADOS-REDIS.md) · [k6 y PostGIS](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49468449100)

Queda ejecutar el protocolo de usabilidad con participantes y medir la capacidad de la VM pública. El escenario de 2.000 usuarios virtuales sigue siendo un objetivo por validar. Las pruebas automatizadas de interfaz y las mediciones de laboratorio sustentan el alcance actual de esos criterios.

[Protocolo de usabilidad](08-pruebas/USABILIDAD-Y-SUSTENTACION.md) · [Resultados detallados](08-pruebas/RESULTADOS-PRUEBAS.md)

## 4. Despliegue, operación y sustentación

| Elemento | Configuración verificada |
| --- | --- |
| Web pública | Cloudflare Pages sirve el frontend en el dominio `incendiosedaperu.dev` mediante HTTPS. |
| Dominio, DNS y CDN | El dominio figura activo con SSL en Pages. Su registro CNAME apunta a `incendios-eda-peru.pages.dev` con el proxy de Cloudflare habilitado. |
| Backend | FastAPI, PostgreSQL/PostGIS, Redis y RabbitMQ operan con Docker Compose en una VM de Azure. Caddy publica la API por HTTPS. |
| Integración pública | `/api/ready` confirmó PostGIS, Redis, RabbitMQ y los consumidores disponibles. Azure aceptó el origen `https://incendiosedaperu.dev` y se confirmó el inicio de sesión desde el dominio. |
| Versiones y CI/CD | El despliegue de Pages se compiló desde `main` en `ea5f3b3`. El backend se instaló en Azure desde `fix/rubrica-calidad-e2e-cloudflare` en `f21d731`. GitHub Actions ejecuta las pruebas y el frontend tiene despliegue automático desde Git. La publicación del backend en Azure se hizo manualmente. |

[Ver sistema publicado](https://incendiosedaperu.dev/) · [Estado público de la API](https://incendios-eda-api.northcentralus.cloudapp.azure.com/api/ready) · [Guía de operación en Azure](operacion/DESPLIEGUE-AZURE.md)

La sustentación muestra el inicio de sesión, el mapa, un filtro por fuente y fecha, el estado de las fuentes y la descarga del CSV. Como evidencia del despliegue se presenta la fila del dominio activo con SSL en Pages y el registro CNAME con estado Proxied. Los resultados de GitHub Actions respaldan las pruebas y el repositorio permite revisar el diseño, el código y las migraciones.

El proyecto demuestra la integración de un panel público con una API autenticada y un flujo de observaciones basado en eventos. La evaluación con usuarios y una prueba de carga sobre la infraestructura pública permitirán precisar los límites de operación.

[Guion de sustentación](08-pruebas/USABILIDAD-Y-SUSTENTACION.md#guion-de-sustentación-de-cinco-minutos)
