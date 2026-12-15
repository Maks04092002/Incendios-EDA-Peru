# Usabilidad y sustentación

**Estado:** instrumento y guion preparados; no se han registrado sesiones ni resultados de participantes en este documento. Las métricas corresponden a M-USA-01 y M-USA-02 del [plan de calidad](../01-analisis-de-sistema/medicion-atributos-calidad.md).

## Protocolo de evaluación de usabilidad

**Objetivo:** observar si una persona puede consultar focos, entender el estado de las fuentes y exportar información sin ayuda. Aplicar las mismas tareas y preguntas a cada participante con una cuenta de prueba y datos controlados. Una prueba exploratoria con al menos tres personas de perfiles previstos aporta hallazgos iniciales; no representa a toda la población usuaria.

**Preparación:** registrar versión/commit, fecha, dispositivo, navegador, tamaño de pantalla y entorno (local o URL). Verificar acceso, mapa, datos disponibles y exportación antes de iniciar. El facilitador explica que se evalúa la interfaz, solicita consentimiento verbal para registrar resultados anónimos y recuerda que puede detenerse; no pedir nombres, contraseñas ni datos personales. No grabar sin consentimiento específico. Usar códigos P01, P02, etc. y registrar solamente lo necesario.

**Procedimiento:** entregar las tareas de una en una sin indicar dónde pulsar. Medir desde la lectura de la tarea hasta la acción final; anotar cada acción equivocada o interpretación incorrecta que requiera rectificación, y cualquier ayuda. Marcar *completada sin ayuda*, *completada con ayuda*, *no completada* o *no evaluable* si hay un fallo ajeno a la persona. No contar las tareas no evaluables en el denominador. Para evitar variación de fuentes, preparar un conjunto de prueba conocido y anotar la fuente y fecha usadas.

| Tarea | Indicación para la persona | Criterio observable de finalización |
|---|---|---|
| T1 · Acceso | «Ingresa con la cuenta de prueba entregada». | Abre la pantalla de vigilancia con sesión iniciada. |
| T2 · Observaciones | «Busca las observaciones de la fuente y fecha que te indique». | Aplica ambos filtros y muestra la lista correspondiente. |
| T3 · Fuentes | «Encuentra cuándo se consultó SENAMHI y explica su estado». | Ubica la última consulta y distingue boletín disponible, pendiente o error según lo mostrado. |
| T4 · Exportación | «Descarga las observaciones filtradas». | Descarga un CSV que se abre con columnas separadas en Excel o una aplicación compatible. |
| T5 · Salida | «Finaliza tu sesión». | Regresa a la pantalla de acceso. |

### Registro anónimo por participante

Fecha: ______  Código: ______  Consentimiento: sí / no  Commit: ______  Entorno: ______  Dispositivo/navegador: ______  Fuente y fecha de prueba: ______

| Tarea | Resultado: sin ayuda / con ayuda / no completada / no evaluable | Tiempo en segundos | Errores | Ayuda o causa no evaluable |
|---|---|---:|---:|---|
| T1 | | | | |
| T2 | | | | |
| T3 | | | | |
| T4 | | | | |
| T5 | | | | |

**Preguntas posteriores:** calificar de 1 (muy difícil) a 5 (muy fácil): facilidad general ___; facilidad para encontrar fuentes ___; claridad de la exportación ___. ¿Qué fue difícil? ______ ¿Qué mejoraría? ______

**Informe posterior:** para cada tarea y el total, calcular `completadas sin ayuda / tareas evaluables × 100`; informar también completadas con ayuda, no completadas y no evaluables por separado. Resumir mediana de tiempo por tarea, número de errores y distribución de respuestas (1–5), con cantidad de participantes y observaciones anonimizadas. No hay umbral de aceptación previo definido: registrar los resultados y acordar mejoras sin calificarlos como cumplimiento automático. Conservar evidencias sin credenciales ni datos personales.

## Guion de sustentación de cinco minutos

| Tiempo | Contenido y evidencia a mostrar |
|---|---|
| 0:00–0:40 | Problema y alcance: monitoreo de focos en Perú y condiciones meteorológicas; un foco de calor requiere verificación y no confirma un incendio. Mostrar objetivo y fuentes. |
| 0:40–1:30 | Arquitectura: React/MapLibre consulta FastAPI; ingesta de SERFOR/NASA FIRMS y consulta SENAMHI; RabbitMQ, consumidores, PostGIS y Redis. Apoyarse en [C4](../04-modelo-c4/Nivel2-DiagramadeContenedores.md). |
| 1:30–3:00 | Demostración: iniciar sesión con cuenta de prueba; mostrar mapa, filtros, fecha y fuente de una observación; consultar estado y última consulta de SENAMHI; descargar CSV y abrirlo. Indicar si el entorno es local o público y explicar estados sin datos. |
| 3:00–4:00 | Calidad: mostrar [rúbrica](RUBRICA-ENTREGABLES.md) y [CI del 14/12](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/49466110924): 106 pruebas backend y caso E2E en Chromium. Son resultados de ese workflow, no una garantía del despliegue actual. Carga observada hasta 10 usuarios virtuales; 2.000 es objetivo pendiente. |
| 4:00–4:40 | Publicación e integración: mostrar frontend en `https://incendios-eda-peru.pages.dev` y, **solo si está conectado y probado**, URL de API HTTPS, login y actualización desde Pages. Si no lo está, indicarlo y demostrar la integración local. |
| 4:40–5:00 | Cierre: mencionar estado de SENAMHI, evaluación experimental, pendientes de usabilidad y disponibilidad; mostrar repositorio y documentación. |

**Registro de integración pública para completar después de comprobarla:** fecha/hora ______; commit ______; frontend ______; API HTTPS ______; login desde Pages ______; `/api/ready` ______; lectura de fuentes ______; E2E ______; enlace a evidencia sin secretos ______. El dominio de Pages por sí solo no demuestra que la API y los trabajadores estén operativos.
