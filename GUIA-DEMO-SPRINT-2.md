# Guía de demostración — Sprint 2

Esta secuencia usa solo el entorno local y datos demo. No presentar las observaciones como incendios confirmados ni las reglas como predicciones científicas validadas.

## Preparación

1. Iniciar PostgreSQL/PostGIS, RabbitMQ y Redis con [07-infraestructura/DESPLIEGUE.md](07-infraestructura/DESPLIEGUE.md).
2. Iniciar FastAPI en `127.0.0.1:8001` con `VIGILANCIA_AUTOMATICA=0` en un esquema demo, además de los tres consumidores RabbitMQ y el WebGIS.
3. Abrir Swagger, RabbitMQ Management y el WebGIS. Usar un administrador de demostración configurado localmente; no proyectar variables ni tokens.

## Recorrido sugerido

| Paso | Demostración | Evidencia visible |
|---:|---|---|
| 1 | Abrir WebGIS e iniciar sesión | Mapa, controles de capas, tabla, filtros y estado de las fuentes |
| 2 | Abrir `/docs` | Contrato OpenAPI y endpoints protegidos |
| 3 | En un esquema nuevo, activar `alertas_demo` en Swagger y enviar `POST /api/ingesta` con `fuente: demo` | `202`, 4 publicados y 1 registro rechazado por coordenada inválida |
| 4 | Consultar `/api/ingesta/estado` y `/api/alertas` | Modo del broker y una alerta de canal `SIMULADO` después del procesamiento |
| 5 | Abrir RabbitMQ Management | Exchange `incendios.eventos`, bindings, tres consumidores y DLQ |
| 6 | Mostrar PostgreSQL/PostGIS | Registros, SRID 4326, índices y ejecución de `analisis.sql` en solo lectura |
| 7 | Ejecutar/mostrar Redis | PING autenticado, una clave de consulta, TTL y resultados de `medir.py` |
| 8 | Ejecutar `npm run test:coverage` | Pruebas Jest y porcentajes; las seis de integración requieren API y base de prueba aisladas |
| 9 | Ejecutar Pytest con esquema de prueba | 56 pruebas aprobadas en la [revisión del 4/12](ESTADO-SPRINT-2.md) |
| 10 | Abrir GitHub Actions tras el push | Job CI, servicios aislados y artefactos |
| 11 | Mostrar la [progresión k6](09-validacion-atributos-calidad/evidencias/k6-progresion-2026-12-04.md) | 1 y 10 VUs ejecutados. Los niveles hasta 2.000 VUs quedan configurados para un entorno con recursos suficientes. |
| 12 | Cerrar con la matriz de calidad | Cumple, parcialmente cumplido y pendientes sin ocultarlos |

## Comandos breves

```powershell
# Infraestructura (configurar POSTGRES_PASSWORD según la guía de despliegue)
Set-Location C:\Incendios-EDA-Peru\07-infraestructura
docker compose --env-file .env.local -f compose.servicios.yml up -d
# En terminales separadas, después de preparar las variables, inicie:
# ./scripts/iniciar.ps1 -Rol api
# ./scripts/iniciar.ps1 -Rol persistencia
# ./scripts/iniciar.ps1 -Rol procesamiento
# ./scripts/iniciar.ps1 -Rol alertas

# Análisis SQL de solo lectura
Get-Content postgresql/analisis.sql | docker exec -i 06-implementacion-postgres-1 psql -U incendios -d incendios

# Frontend
cd ../06-implementacion/frontend
npm run test:coverage
npm run build

# Backend, con variables TEST_DATABASE_URL y TEST_REDIS_URL de prueba
cd ../backend
python -m pytest -q app/tests --cov=app --cov-branch
```

Los nombres de contenedor, usuarios y contraseñas pueden variar por entorno. Los archivos `.env.example` documentan nombres de variables, no valores secretos.
