# Revisión de criterios de entrega

Estado revisado el 14/12/2026 a partir de los documentos versionados, resultados disponibles y compilación local. “Parcial” significa que existe implementación, pero falta la prueba o evidencia indicada. No se atribuye cumplimiento a ejecuciones todavía no observadas.

| N.º | Criterio | Estado actual | Evidencia y pendiente concreto |
| ---: | --- | --- | --- |
| 1 | Identificación del problema y requerimientos | Documentado | [Análisis del sistema](../01-analisis-de-sistema/03-requisitos-funcionales.md), actores e historias de usuario. |
| 2 | Análisis y diseño del sistema | Documentado | [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md) y decisiones arquitectónicas. |
| 3 | Arquitectura de bajo y alto nivel | Documentado | [Vistas C4](../04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md) y [arquitectura](../02-arquitectura-de-software/arquitectura-inicial.md). |
| 4 | Desarrollo basado en SDD | Implementado | Seis SDD versionados en [`05-especificaciones-sdd`](../05-especificaciones-sdd/README.md), vinculados a módulos. |
| 5 | Pruebas unitarias e integración | Verificado en CI | Pytest: 106 aprobadas y 77 % de cobertura backend. Jest, pruebas REST y build frontend completaron el [workflow del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924). La ejecución local unitaria omite seis casos REST cuando no hay API. |
| 6 | Pruebas End to End | Verificado en CI | El caso Playwright de login, navegación a observaciones, exportación CSV y cierre terminó correctamente en Chromium en el [workflow del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924). |
| 7 | Interfaz y experiencia de usuario | Parcial | Interfaz React accesible con estados, filtros, mapa y exportación. No existe estudio moderado con usuarios, tareas y resultados. |
| 8 | Escalabilidad del frontend y backend | Parcial | Build Cloudflare aprobado; k6 real hasta 10 VUs y prueba previa de smoke a 1 VU. No se demostró capacidad objetivo ni concurrencia alta. |
| 9 | Escalabilidad de base de datos | Parcial | PostGIS, índices espaciales y análisis de consultas documentados. Las muestras pequeñas no prueban volumen de producción. |
| 10 | Dominio/subdominio, DNS y CDN | Parcial | La publicación Pages generó `incendios-eda-peru.pages.dev`. No hay dominio propio ni API permanente validada; el subdominio de Pages sirve el frontend. |
| 11 | Implementación de caché | Implementado y medido | Redis cache-aside. Ensayo de 30 lecturas: media −34,66 % y p95 −29,30 %; resultado acotado al entorno local. |
| 12 | CI/CD | Parcial | GitHub Actions ejecutó todas las suites y compiló Pages en verde. La publicación de Pages está conectada a GitHub; el backend todavía no tiene despliegue automatizado ni servidor permanente. |
| 13 | Pruebas de carga k6 | Parcial | Escenarios k6 versionados; ejecución real reportada de hasta 10 VUs. 2.000 VUs están configurados como escenario futuro, no demostrados. |
| 14 | Código fuente y base de datos en GitHub | Implementado | Código y scripts/migraciones versionados. No se suben datos operativos ni credenciales al repositorio. |
| 15 | Informe final | Documentado | [Informe de atributos de calidad](../09-validacion-atributos-calidad/INFORME-FINAL.md), resultados y limitaciones. |
| 16 | Presentación y dominio del tema | Pendiente de evidencia | La presentación debe mostrar arquitectura, demo y resultados reales; no se registra una evaluación de exposición en el repositorio. |

## Siguiente hito de publicación

El frontend estático ya está publicado en Cloudflare Pages, pero no se debe presentar el sistema como operativo públicamente hasta conectar `VITE_API_URL` a una API HTTPS persistente y validar CORS, login y `/api/health` desde Pages. La API requiere PostgreSQL/PostGIS, Redis, RabbitMQ y consumidores; Pages por sí solo no los aloja. Después de integrar esos servicios, ejecutar el E2E contra el despliegue y repetir k6 progresivamente con límites acordados.
