# Validación funcional de seguridad

## Alcance ejecutado

Las pruebas de integración aisladas verificaron los siguientes casos no destructivos:

| Caso | Resultado | Evidencia |
| --- | --- | --- |
| Ruta protegida sin token | 401 | `test_autorizacion_y_auditoria`; `integration.test.js` |
| JWT inválido | 401 | `integration.test.js` |
| Credencial inválida | 401 | ambas suites |
| Analista modifica configuración administrativa | 403 | ambas suites |
| Entrada fuera de política (`alertas_demo` no booleano) | 422 | `test_autorizacion_y_auditoria` |
| Usuario desactivado intenta consultar | 401 | `test_autorizacion_y_auditoria` |
| Usuarios listados sin hash | aprobado | `test_autorizacion_y_auditoria` |

Los siete casos definidos se aprobaron; para el alcance de `M-SEG-01` se obtuvo 100% de autorizaciones esperadas. La inspección de rutas cubrió los endpoints administrativos definidos en OpenAPI y no identificó una ruta administrativa accesible al analista dentro de esos casos. Esto no equivale a una auditoría de vulnerabilidades, pruebas de penetración ni certificación de seguridad.

## Protección de secretos

`.gitignore` excluye variables locales, entornos virtuales, `node_modules`, builds y reportes completos. Las colecciones y ejemplos de configuración deben contener sólo variables de ejemplo; la clave NASA FIRMS, contraseñas y JWT no se versionan.
