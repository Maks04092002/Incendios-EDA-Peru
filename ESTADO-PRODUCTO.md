# Estado del producto RC4

**Revisión:** 8 de diciembre de 2026. **Alcance:** código y entorno local. Todavía no existe una instalación pública de esta revisión.

## Módulos y flujo

| Módulo | Implementación comprobable | Límite vigente |
|---|---|---|
| M1 · Ingesta satelital | Consulta programada de SERFOR y NASA FIRMS, normalización y publicación de eventos. | NASA FIRMS requiere una clave privada en el servidor; la frecuencia de observación depende de la fuente. |
| M2 · Puntos de calor | Persistencia PostGIS, consulta REST, filtros, detalle y CSV limpio para Excel. | Las coordenadas son observaciones, no incendios confirmados. |
| M3 · Evaluación | Procesamiento asíncrono y regla experimental con contexto disponible. | No constituye un modelo predictivo validado; no se asigna riesgo científico a focos reales sin contexto suficiente. |
| M4 · Monitoreo | WebGIS, mapa, estado de fuentes y consulta de áreas meteorológicas vigentes de SENAMHI. | Un boletín vencido se retira; mientras se publica uno nuevo el estado es «Esperando boletín vigente». |
| M5 · Alertas | Avisos de revisión en el panel y alertas simuladas para datos de prueba. | No hay notificaciones de emergencia externas. |
| M6 · Administración | Usuarios, roles, JWT, auditoría, cambio de clave y restablecimiento asistido por administrador. | El correo de recuperación autónoma no está implementado. |

El backend separa dominio, aplicación, adaptadores e infraestructura. RabbitMQ transporta eventos entre la ingesta, persistencia, procesamiento y alertas; PostgreSQL/PostGIS conserva datos y Redis acelera consultas de puntos. La API y el cliente React usan contratos REST. Los diagramas [C4](04-modelo-c4/) y la [especificación funcional](05-especificaciones-sdd/README.md) describen esas responsabilidades.

## Verificación de esta revisión

- Pytest con PostgreSQL/PostGIS, Redis y un vhost RabbitMQ de pruebas aislado: **102 aprobadas**. No se midió cobertura backend en esta ejecución.
- Jest: **45 pruebas de componentes y funciones aprobadas**; las **6 pruebas REST** también aprobaron en una ejecución separada contra una API y un esquema aislados. La cobertura frontend de sentencias fue **70,36 %**; las pruebas simulan el mapa y no miden WebGL real. Consulte los [resultados detallados](08-pruebas/RESULTADOS-PRUEBAS.md).
- Compilación Vite local y compilación para Cloudflare aprobadas. La prueba de Cloudflare usó un origen HTTPS de validación; el despliegue real requiere sustituirlo por la API propia. El validador rechaza URL de API ausente, HTTP, localhost y dominios de ejemplo.
- La observación local del 8/12 mostró SERFOR y NASA FIRMS disponibles. SENAMHI ofrecía un producto fechado el 7/12: no se debe presentar como boletín vigente del día 8/12. Esta revisión diferencia esa espera de un fallo de conexión.

## Atributos de calidad

| Atributo | Evidencia disponible | Pendiente antes de afirmar cumplimiento integral |
|---|---|---|
| Rendimiento | Pruebas locales, Redis y progresión HTTP hasta 10 usuarios virtuales documentadas en la [matriz](09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). | Latencia sostenida y p99 en infraestructura de destino. |
| Escalabilidad | Flujo asíncrono y ensayo acotado de un consumidor. | Comparación entre réplicas y carga progresiva hasta el objetivo de 2.000 usuarios virtuales. |
| Fiabilidad y disponibilidad | Deduplicación de eventos, reintentos y recuperación de un consumidor en entorno aislado. | Metas RTO/RPO, recuperación de API y ensayo de fallos en despliegue real. |
| Seguridad | JWT, roles, pruebas 401/403, CORS y secretos fuera de Git. | Revisión de exposición pública, rotación de secretos y respaldo del servidor. |
| Mantenibilidad e interoperabilidad | Capas separadas, OpenAPI, contratos de eventos, pruebas automatizadas y adaptadores de fuentes. | CI sobre el commit publicado y comprobación con los servicios del despliegue. |
| Usabilidad | Pruebas automatizadas de flujos del WebGIS. | Prueba de tareas con personas y accesibilidad en navegador y móvil. |

Los resultados anteriores tienen el alcance, fecha y entorno descritos en la [matriz de calidad](09-validacion-atributos-calidad/MATRIZ-VALIDACION.md). Ninguno demuestra por sí solo disponibilidad continua ni capacidad para 2.000 usuarios.

## Preparación de despliegue

El frontend puede compilarse para **Cloudflare Pages** con `npm run build:cloudflare` y `VITE_API_URL` apuntando al origen HTTPS real. El backend actual necesita un servidor permanente para FastAPI, consumidores, PostgreSQL/PostGIS, RabbitMQ y Redis. La [guía de Cloudflare](operacion/DESPLIEGUE-CLOUDFLARE.md) especifica el orden de instalación, variables privadas y pruebas de aceptación.

**Faltan para publicar:** servidor permanente, dominio HTTPS de API, configuración de Cloudflare Pages, respaldo de la base y comprobación extremo a extremo después de la publicación. La copia local no permanece disponible cuando se apaga la PC. Publique los commits revisados en el repositorio Git antes de conectar Pages.
