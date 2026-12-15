# Revisión de criterios de entrega

Estado revisado el 14/12/2026 a partir de los documentos versionados, resultados disponibles y compilación local. “Parcial” significa que existe implementación, pero falta la prueba o evidencia indicada. No se atribuye cumplimiento a ejecuciones todavía no observadas.

| N.º | Criterio | Estado actual | Evidencia y pendiente concreto |
| ---: | --- | --- | --- |
| 1 | Identificación del problema y requerimientos | Documentado | [Análisis del sistema](../01-analisis-de-sistema/03-requisitos-funcionales.md), actores e historias de usuario. |
| 2 | Análisis y diseño del sistema | Documentado | [Diseño interno](../03-diseño-de-software/diseño-interno/diseño-interno-de-modulos.md) y decisiones arquitectónicas. |
| 3 | Arquitectura de bajo y alto nivel | Documentado | [Vistas C4](../04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md) y [arquitectura](../02-arquitectura-de-software/arquitectura-inicial.md). |
| 4 | Desarrollo basado en SDD | Implementado | Seis SDD versionados en [`05-especificaciones-sdd`](../05-especificaciones-sdd/README.md), vinculados a módulos. |
| 5 | Pruebas unitarias e integración | Parcial | Jest: 45 aprobadas, 6 omitidas en ejecución unitaria; Pytest: 102 aprobadas en la ejecución registrada. Integración REST pasó en una ejecución separada. Falta repetir la integración en CI tras este cambio. |
| 6 | Pruebas End to End | Preparado; pendiente de CI | Se agregó un recorrido Playwright de login, consulta, exportación CSV y cierre de sesión. `playwright test --list` detecta un caso; no se declara aprobado hasta que GitHub Actions lo ejecute. |
| 7 | Interfaz y experiencia de usuario | Parcial | Interfaz React accesible con estados, filtros, mapa y exportación. No existe estudio moderado con usuarios, tareas y resultados. |
| 8 | Escalabilidad del frontend y backend | Parcial | Build Cloudflare aprobado; k6 real hasta 10 VUs y prueba previa de smoke a 1 VU. No se demostró capacidad objetivo ni concurrencia alta. |
| 9 | Escalabilidad de base de datos | Parcial | PostGIS, índices espaciales y análisis de consultas documentados. Las muestras pequeñas no prueban volumen de producción. |
| 10 | Dominio/subdominio, DNS y CDN | Parcial | La publicación Pages generó `incendios-eda-peru.pages.dev`. No hay dominio propio ni API permanente validada; el subdominio de Pages sirve el frontend. |
| 11 | Implementación de caché | Implementado y medido | Redis cache-aside. Ensayo de 30 lecturas: media −34,66 % y p95 −29,30 %; resultado acotado al entorno local. |
| 12 | CI/CD | Parcial | GitHub Actions instala servicios de prueba, ejecuta suites y compila. Esta revisión añade Playwright; falta ejecutar el workflow actualizado. |
| 13 | Pruebas de carga k6 | Parcial | Escenarios k6 versionados; ejecución real reportada de hasta 10 VUs. 2.000 VUs están configurados como escenario futuro, no demostrados. |
| 14 | Código fuente y base de datos en GitHub | Implementado | Código y scripts/migraciones versionados. No se suben datos operativos ni credenciales al repositorio. |
| 15 | Informe final | Documentado | [Informe de atributos de calidad](../09-validacion-atributos-calidad/INFORME-FINAL.md), resultados y limitaciones. |
| 16 | Presentación y dominio del tema | Pendiente de evidencia | La presentación debe mostrar arquitectura, demo y resultados reales; no se registra una evaluación de exposición en el repositorio. |

## Siguiente hito de publicación

El frontend estático ya puede publicarse en Cloudflare Pages, pero no se debe presentar el sistema como operativo públicamente hasta conectar `VITE_API_URL` a una API HTTPS persistente y validar CORS, login y `/api/health` desde Pages. La API requiere PostgreSQL/PostGIS, Redis, RabbitMQ y consumidores; Pages por sí solo no los aloja. Después de integrar esos servicios, ejecutar el E2E, comprobar el despliegue y repetir k6 progresivamente con límites acordados.
