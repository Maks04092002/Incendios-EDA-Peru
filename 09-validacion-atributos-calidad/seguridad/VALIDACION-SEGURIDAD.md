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

Los siete casos anteriores se aprobaron. Una prueba unitaria adicional verificó que el servicio JWT rechaza un token expirado; falta comprobar ese caso mediante HTTP. Solo se probó explícitamente el acceso del analista a la modificación de configuración; eso no demuestra que todas las rutas administrativas rechacen ese rol. Quedan pendientes las pruebas de CORS y autorización de cada ruta sensible. Esto no equivale a una auditoría de vulnerabilidades ni certificación de seguridad.

## Protección de secretos

`.gitignore` excluye variables locales, entornos virtuales, `node_modules`, builds y reportes completos. Las colecciones y ejemplos de configuración deben contener sólo variables de ejemplo; la clave NASA FIRMS, contraseñas y JWT no se versionan.
