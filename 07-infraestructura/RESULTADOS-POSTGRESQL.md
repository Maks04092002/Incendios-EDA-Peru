# Resultados PostgreSQL y PostGIS

## Condiciones de ejecución

- Fecha: 27 de noviembre de 2026.
- Motor local: PostgreSQL 16.16 con PostGIS 3.7.
- Esquema de aplicación inspeccionado: `incendios`.
- Script ejecutado: `postgresql/analisis.sql`.
- Garantía del script: solo `SELECT` y `EXPLAIN`; no elimina ni modifica registros.

## Integridad e inventario

| Tipo de evento | Registros | IDs únicos | Duplicados |
| --- | ---: | ---: | ---: |
| `PuntoCalorDetectado` | 4 | 4 | 0 |
| `EvaluacionRiesgoCalculada` | 4 | 4 | 0 |
| Total observado | 8 | 8 por clave tipo/ID | 0 |

El tamaño total de `incendios.registros` fue **88 kB**. Es una muestra operativa pequeña; no permite extrapolar tiempos a grandes volúmenes.

Los índices observados fueron la clave primaria por `(tipo,id)`, `idx_registros_fecha`, `idx_registros_punto`, `idx_registros_fuente` y el GiST espacial `idx_registros_geom`. Las geometrías almacenadas usaron SRID **4326**.

## Planes observados

| Consulta | Plan elegido | Planning Time | Execution Time |
| --- | --- | ---: | ---: |
| Eventos por tipo y fecha | Bitmap Index Scan / Bitmap Heap Scan sobre `idx_registros_fuente` | 0.132 ms | 1.195 ms |
| Intersección espacial con sobre Perú | Index Scan sobre `idx_registros_geom` y `ST_Intersects` | 14.238 ms | 2.682 ms |

Las salidas se obtuvieron con `EXPLAIN (ANALYZE, BUFFERS)`. El plan espacial demuestra uso de GiST en la consulta observada; el mayor tiempo de planificación es visible y debe mantenerse en futuras líneas base.

## Comparación con escaneo secuencial

No se deshabilitó el planificador ni se forzó un escaneo secuencial sobre la tabla de aplicación. Con ocho filas, esa comparación no sería representativa y podría perturbar una base compartida. El contraste honesto disponible es que PostgreSQL eligió índices para las dos consultas anteriores.

Para completar una comparación cuantitativa, cree primero un esquema aislado con eventos **sintéticos**, ejecute los dos planes sobre la misma consulta y conserve `BUFFERS`, tiempos y tamaño de muestra. No mezcle esos resultados con las observaciones reales.

## Reproducción

```powershell
Get-Content postgresql/analisis.sql | docker compose -f ../06-implementacion/compose.postgis.yml exec -T postgres psql -U incendios -d incendios
```

Ejecute el comando desde `07-infraestructura`; adapte solo las credenciales locales privadas. Revise la salida sin publicar coordenadas ni datos originales.

## Limitaciones

- Los resultados son locales y dependen de caché, CPU, disco, contenedor y tamaño de tabla.
- Los registros existentes no fueron alterados.
- La consulta espacial valida el índice y semántica `ST_Intersects`, no la cobertura territorial oficial ni una evaluación científica de incendio.

Referencias: [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html) y [PostGIS ST_Intersects](https://postgis.net/docs/ST_Intersects.html).
