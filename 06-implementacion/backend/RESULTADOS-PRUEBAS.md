# Resultados de verificación del incremento PostgreSQL/PostGIS

## Ejecución real en el entorno de preparación

- Comando: `python -m pytest -q app/tests`.
- Resultado: **7 aprobadas, 9 omitidas, 0 fallidas** (16 casos recolectados).
- Las siete pruebas sin conexión verifican coordenadas inválidas (tres casos), identidad y datos faltantes, publicación fallida, fuente real no evaluada y contrato incompleto.
- Las nueve pruebas omitidas necesitan una instancia PostgreSQL con PostGIS y `TEST_DATABASE_URL`. Incluyen flujo EDA, deduplicación, consultas, filtros espaciales, exportación, usuarios, permisos, auditoría, reintentos, correlación, Swagger y conflicto de usuarios.
- Se verificó la compilación sintáctica del código Python y la generación de OpenAPI (14 rutas).

No hay servidor PostgreSQL/PostGIS, Docker ni controlador Psycopg instalable en este entorno. No se ejecutó la migración SQL ni se verificó una conexión real. No se declara la cobertura anterior del prototipo como cobertura de este incremento. La compilación WebGIS tampoco se ha ejecutado en esta revisión.

## Reproducción en Windows

Consultar README del apartado 06, sección 8. Con la base de pruebas configurada, ejecutar `python -m pytest -q app/tests -rs` desde backend con el intérprete del entorno virtual. Guardar los resultados reales. No interpretar pruebas omitidas como aprobadas.

## Pendiente

Jest, cobertura, CI/CD, RabbitMQ real, caché, análisis de consultas, rendimiento y demás atributos de calidad se desarrollarán en 07–09. No se presentan valores estimados como mediciones.

## Evidencias posteriores en Windows — 27/11/2026

Se observaron en las capturas del usuario: contenedor PostgreSQL healthy en puerto 5434, PostGIS 3.7.0 habilitado, FastAPI en 8001, Swagger 0.2.0, salud HTTP 200, JWT de administrador emitido, rechazo HTTP 401, ingesta HTTP 202 (4 publicaciones, 1 rechazo por coordenadas inválidas, 0 fallos de publicación) y consulta de puntos HTTP 200. El usuario confirmó que el mapa satelital mejorado se visualiza. Estas son verificaciones manuales, no un nuevo reporte Pytest.

El usuario indicó haber concluido el paso 20. No se recibió la salida de pytest ni el porcentaje de cobertura. Adjuntar el resultado real de la terminal; no declarar 16 aprobadas o cobertura específica sin evidencia. Usar preferentemente `incendios_test` como base de pruebas, aunque los casos crean esquemas temporales aislados.
