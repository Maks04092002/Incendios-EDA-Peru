# Incendios EDA Perú

Plataforma de monitoreo de observaciones satelitales de puntos de calor en el Perú, evaluación experimental y visualización geoespacial. Un punto de calor no confirma un incendio, y la evaluación implementada no es un modelo predictivo validado.

## Estado del producto

**Revisión vigente RC4:** [módulos, calidad y preparación de despliegue](ESTADO-PRODUCTO.md). La instalación local RC4 usa el supervisor de `operacion/` en la raíz del paquete.

La versión local se ha probado con PostgreSQL/PostGIS, RabbitMQ y Redis. El inventario de evidencias y límites vigentes está en [Estado del producto](ESTADO-PRODUCTO.md); los informes fechados permanecen en [Infraestructura](07-infraestructura/README.md), [Pruebas](08-pruebas/README.md) y [Calidad](09-validacion-atributos-calidad/README.md).

## Vigilancia automática del Perú

El backend consulta el visor geográfico de SERFOR para mostrar focos satelitales recientes y emitir avisos de revisión en el panel. Si el servidor tiene `NASA_FIRMS_MAP_KEY`, añade detecciones de NASA FIRMS cada 30 minutos. También consulta la vigilancia meteorológica FWI de SENAMHI y destaca las principales áreas de peligro alto, muy alto y extremo. Cada fuente muestra su estado y la hora de la última actualización. Los focos requieren verificación en campo y el peligro meteorológico describe condiciones favorables al fuego. [Guía de monitoreo y operación](06-implementacion/README.md#vigilancia-automática-del-perú)

```mermaid
flowchart LR
  F[SERFOR, NASA FIRMS o fuente demo] --> A[FastAPI / ingesta]
  A --> X[(RabbitMQ: incendios.eventos)]
  X --> P[Consumidor persistencia]
  X --> R[Consumidor procesamiento]
  R --> N[Consumidor alertas]
  P --> DB[(PostgreSQL + PostGIS)]
  R --> DB
  N --> DB
  W[WebGIS React + MapLibre] --> A
  A --> C[(Redis cache-aside)]
  C --> DB
```

La API REST sirve consultas, autenticación y administración. RabbitMQ transporta los eventos `PuntoCalorDetectado`, `EvaluacionRiesgoCalculada` y `AlertaGenerada`; los efectos persistidos son idempotentes por identidad de evento. Redis acelera únicamente consultas de puntos de calor, con TTL configurable de 15 segundos. No almacena credenciales, JWT ni datos administrativos.

## Tecnologías

| Área | Tecnología |
|---|---|
| API y reglas | Python, FastAPI, Pydantic |
| Eventos | RabbitMQ 4, AMQP, Pika |
| Datos | PostgreSQL 16, PostGIS 3.7 |
| Caché | Redis 7, cache-aside |
| WebGIS | React 18, Vite, MapLibre GL JS |
| Verificación | Jest, React Testing Library, Pytest, pytest-cov, Postman, k6 |

## Estructura relevante

```text
01-analisis-de-sistema/             Línea base de requisitos y escenarios
05-especificaciones-sdd/            Criterios de aceptación
06-implementacion/                  API, workers, WebGIS y contratos
07-infraestructura/                 Compose, scripts, análisis y evidencias
08-pruebas/                         Plan, matriz, Postman y coberturas
09-validacion-atributos-calidad/    Escenarios k6 y matriz de calidad
ESTADO-PRODUCTO.md                  Revisión vigente y requisitos de despliegue
operacion/                          Instalación, configuración y despliegue
```

## Ejecución local

Requiere Docker Desktop, Python 3.12, Node.js y PowerShell. Desde la raíz de la copia RC4:

```powershell
.\operacion\Instalar.ps1
.\operacion\Iniciar.ps1
```

`Iniciar.ps1` supervisa la API, tres consumidores, la interfaz y las dependencias locales. Las cuentas de prueba se generan en `.runtime/cuentas.json` y los secretos de servicios en `.runtime/infra.env`; ambos archivos permanecen fuera de Git. Para detener el entorno, ejecutar en otra terminal:

```powershell
.\operacion\Apagar.ps1
```

| Recurso | Dirección local RC4 |
|---|---|
| WebGIS | `http://127.0.0.1:38811/` |
| API | `http://127.0.0.1:38584/api/ready` |
| Swagger local | `http://127.0.0.1:38584/docs` |

La [guía de fuentes](operacion/README-FUENTES.md) explica la consulta automática y las claves privadas. Esta instalación usa puertos locales y no equivale a producción.

El frontend usa el subdominio de Cloudflare Pages. La API requiere un origen HTTPS permanente, que puede usar el nombre DNS incluido con la máquina virtual. Consulta la [guía de Azure y Cloudflare Pages](operacion/DESPLIEGUE-AZURE.md).

## Verificación

```powershell
cd 06-implementacion/frontend
npm test
# Cloudflare Pages requiere VITE_API_URL con el origen HTTPS real:
npm run build:cloudflare
cd ../backend
python -m pytest -q app/tests
```

La ejecución local del 8/12/2026 aprobó 102 pruebas backend con PostgreSQL/PostGIS, Redis y RabbitMQ aislado, 45 pruebas de frontend y 6 pruebas REST en una API aislada. El detalle y los límites están en [Estado del producto](ESTADO-PRODUCTO.md). `VITE_API_URL` debe configurarse en el entorno de compilación de Pages; no se coloca ningún secreto en el frontend.

## Resultados de infraestructura

Una comparación controlada de 30 lecturas iguales de cuatro registros redujo la media de 123.395 ms a 80.624 ms con Redis (34.66%). PostgreSQL/PostGIS ejecutó las consultas analizadas y usó los índices B-tree y GiST observados. El flujo real FastAPI → RabbitMQ → tres consumidores → PostgreSQL procesó una ingesta demo duplicada sin crear duplicados: 4 puntos, 4 evaluaciones y 1 alerta. Los detalles reproducibles, alcance y limitaciones están en [07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md](07-infraestructura/RESULTADOS-INFRAESTRUCTURA.md).

## Calidad y CI

El [informe final](INFORME-FINAL.md) reúne el diseño y las evidencias de la [rúbrica de entrega](08-pruebas/RUBRICA-ENTREGABLES.md).

El workflow [ci.yml](.github/workflows/ci.yml) instala dependencias, usa PostGIS y Redis aislados, ejecuta Pytest, inicia una API temporal para integración Jest, compila el frontend y conserva artefactos de cobertura. El [run sobre `f5bf6bf`](https://github.com/Maks04092002/Incendios-EDA-Peru/actions/runs/46066765358) terminó correctamente. Los escenarios k6 incluyen una progresión reproducible hasta 2,000 VUs, diferenciada de la carga realmente ejecutada. Consulte [09-validacion-atributos-calidad/INFORME-FINAL.md](09-validacion-atributos-calidad/INFORME-FINAL.md).

## Límites actuales

- NASA FIRMS funciona con una clave autorizada en el backend. Se verificó una consulta real limitada a Perú y se ejercitaron CSV, límites y reintentos con respuestas simuladas.
- La carga masiva y la comparación de varias instancias de consumidores no se declaran realizadas hasta contar con recursos y resultados de ejecución.
- Las capas territoriales oficiales, notificaciones reales, RTO/RPO y una evaluación de riesgo validada por el dominio quedan fuera de este incremento.

Las decisiones originales se conservan como línea base en [01-analisis-de-sistema](01-analisis-de-sistema/). La operación vigente se describe en [operacion](operacion/).
