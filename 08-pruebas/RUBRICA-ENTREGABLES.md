# Revisión de criterios de entrega

Estado revisado el 15/12/2026. «Parcial» indica que queda la prueba o evidencia indicada.

| N.º | Criterio | Estado actual | Evidencia y pendiente concreto |
| ---: | --- | --- | --- |
| 1 | Identificación del problema y requerimientos | Documentado | [Análisis del sistema](../01-analisis-de-sistema/03-requisitos-funcionales.md), actores e historias de usuario. |
| 2 | Análisis y diseño del sistema | Documentado | [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md) y decisiones arquitectónicas. |
| 3 | Arquitectura de bajo y alto nivel | Documentado | [Vistas C4](../04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md) y [arquitectura](../02-arquitectura-de-software/arquitectura-inicial.md). |
| 4 | Desarrollo basado en SDD | Implementado | Seis SDD versionados en [`05-especificaciones-sdd`](../05-especificaciones-sdd/README.md), vinculados a módulos. |
| 5 | Pruebas unitarias e integración | Verificado en CI | Pytest: 106 aprobadas y 77 % de cobertura backend. Jest, pruebas REST y build frontend completaron el [workflow del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924). La ejecución local unitaria omite seis casos REST cuando no hay API. |
| 6 | Pruebas End to End | Verificado en CI | El caso Playwright de login, navegación a observaciones, exportación CSV y cierre terminó correctamente en Chromium en el [workflow del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924). |
| 7 | Interfaz y experiencia de usuario | Parcial | El E2E verifica el recorrido principal. Está preparado el [protocolo de evaluación](USABILIDAD-Y-SUSTENTACION.md); quedan las sesiones con participantes y sus resultados. |
| 8 | Escalabilidad del frontend y backend | Parcial | Build Cloudflare aprobado y carga de lectura HTTP hasta 50 usuarios virtuales en CI. Queda medir la capacidad del servidor público y comparar réplicas de consumidores. |
| 9 | Escalabilidad de base de datos | Verificada en laboratorio | PostGIS ejecutó la consulta paginada con 5.000 puntos sintéticos. El plan de ejecución y los buffers están en [los artefactos de CI](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49468449100). |
| 10 | Dominio/subdominio, DNS y CDN | Verificado en producción | [incendiosedaperu.dev](https://incendiosedaperu.dev/) está activo por HTTPS en Pages. El registro CNAME apunta a Pages con el proxy de Cloudflare habilitado. Se confirmó el inicio de sesión desde el dominio con la API de Azure. |
| 11 | Implementación de caché | Implementado y medido | Redis cache-aside. Ensayo de 30 lecturas: media −34,66 % y p95 −29,30 %; resultado acotado al entorno local. |
| 12 | CI/CD | CI y publicación del frontend verificadas | GitHub Actions verifica la aplicación y el [arranque integral del servidor](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49469450414). Pages despliega el frontend desde Git. La publicación del backend en Azure se hizo manualmente. |
| 13 | Pruebas de carga k6 | Verificadas hasta 50 VUs | Pasaron 1, 10 y 50 usuarios virtuales en [CI aislado](RESULTADOS-PRUEBAS.md#carga-aislada-del-15122026). Queda el escenario objetivo de 2.000 VUs. |
| 14 | Código fuente y base de datos en GitHub | Implementado | Código y scripts/migraciones versionados. No se suben datos operativos ni credenciales al repositorio. |
| 15 | Informe final | Documentado | El [informe final](../INFORME-FINAL.md) reúne problema, alcance, diseño, pruebas y operación. Las mediciones detalladas están en el [informe de calidad](../09-validacion-atributos-calidad/INFORME-FINAL.md). |
| 16 | Presentación y dominio del tema | Guion preparado | El [guion de cinco minutos](USABILIDAD-Y-SUSTENTACION.md#guion-de-sustentación-de-cinco-minutos) indica qué demostrar. La sustentación se acredita con la exposición. |

## Evidencia del despliegue público

El 15/12/2026 se comprobó el dominio HTTPS en Cloudflare Pages, el origen autorizado en la API de Azure y el inicio de sesión desde la web. El estado de PostgreSQL/PostGIS, Redis, RabbitMQ y los consumidores se verificó mediante [`/api/ready`](https://incendios-eda-api.northcentralus.cloudapp.azure.com/api/ready). [Informe final](../INFORME-FINAL.md) · [Guía de Azure](../operacion/DESPLIEGUE-AZURE.md)
