# Informe final de Incendios EDA Perú

## Problema y aporte

Los equipos que vigilan incendios forestales pueden necesitar consultar varios portales para comparar focos satelitales, condiciones meteorológicas y antecedentes territoriales. El proyecto reúne las observaciones de SERFOR y NASA FIRMS y el peligro meteorológico de SENAMHI en un solo panel. Permite filtrar, revisar el estado de las fuentes y exportar registros para el análisis. Un foco satelital requiere verificación en campo y los avisos del panel sirven como apoyo a la revisión.

Los usuarios previstos son analistas y administradores. Los equipos regionales de gestión del riesgo y de vigilancia forestal podrían usar el panel para priorizar observaciones. La adopción y la utilidad operativa quedan por evaluar con esos usuarios. [Requisitos del sistema](01-analisis-de-sistema/03-requisitos-funcionales.md)

## Diseño e implementación

React y MapLibre presentan el mapa y consultan FastAPI. Los adaptadores consultan las fuentes y publican eventos que RabbitMQ entrega a los consumidores de persistencia, evaluación y alertas. PostgreSQL/PostGIS guarda observaciones y geometrías. Redis almacena temporalmente resultados de consultas. La API aplica autenticación con JWT y distingue las funciones de administradores y analistas.

El diseño de contexto, contenedores, componentes y código está disponible en el [modelo C4](04-modelo-c4/). Las [especificaciones SDD](05-especificaciones-sdd/README.md) describen los seis módulos. El repositorio contiene [migraciones de base de datos](06-implementacion/backend/app/infraestructura/migraciones/) y procedimientos de [operación y respaldo](operacion/).

## Verificación

| Comprobación | Evidencia |
| --- | --- |
| Unidad e integración | GitHub Actions aprobó 106 pruebas Pytest y la suite Jest con API y datos aislados. |
| Extremo a extremo | Chromium verificó inicio de sesión, consulta de observaciones, descarga de CSV y cierre de sesión. |
| Arranque del servidor | Docker Compose inició FastAPI, las dependencias de datos y tres consumidores RabbitMQ. Se verificaron cuatro focos demo y al menos una evaluación. |
| Caché | Una prueba local de 30 consultas reportó una reducción del 29,30 % en p95 con Redis. |
| Escalabilidad | Pasaron tres etapas de k6, con un máximo de 50 usuarios virtuales sobre 5.000 puntos sintéticos en PostGIS. Quedan las pruebas de capacidad del servidor público. |
| Usabilidad | El protocolo y la ficha de observación están preparados. Queda registrar las sesiones con participantes. |

[Ejecución de CI del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466672779) · [Prueba del servidor](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49469450414) · [Medición de Redis](07-infraestructura/RESULTADOS-REDIS.md) · [Evidencias y pendientes de la rúbrica](08-pruebas/RUBRICA-ENTREGABLES.md)

## Despliegue y operación

Cloudflare Pages sirve el frontend. El 15/12/2026 se verificó que la web respondía por HTTPS y que la dirección temporal de la API había dejado de resolver. El plan de publicación usa una VM de Azure y un nombre DNS asignado a su IP pública. El backend se da por publicado cuando se confirme la disponibilidad de la API, el inicio de sesión y el recorrido desde la web. [Web pública](https://incendios-eda-peru.pages.dev/) · [Guía de despliegue y aceptación](operacion/DESPLIEGUE-AZURE.md)

## Sustentación y cierre

La demostración recorre acceso, mapa, filtros, fuentes y exportación. El informe se completa con la URL de la API, el commit instalado, los resultados observados desde Pages y el registro de usabilidad. [Guion y registro de evidencia](08-pruebas/USABILIDAD-Y-SUSTENTACION.md)
