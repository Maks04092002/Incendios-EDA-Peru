-- Solo lectura: no elimina ni modifica registros de la aplicación.
SELECT current_database(), version(), PostGIS_Version();

SELECT tipo, count(*) AS registros, count(DISTINCT id) AS ids_unicos,
       count(*) - count(DISTINCT id) AS duplicados
FROM incendios.registros GROUP BY tipo ORDER BY tipo;

SELECT COALESCE(sum(repeticiones - 1), 0) AS claves_tipo_id_duplicadas
FROM (
    SELECT tipo, id, count(*) AS repeticiones
    FROM incendios.registros GROUP BY tipo, id HAVING count(*) > 1
) AS duplicados;

SELECT indexname, indexdef FROM pg_indexes
WHERE schemaname = 'incendios' AND tablename = 'registros' ORDER BY indexname;

SELECT pg_size_pretty(pg_total_relation_size('incendios.registros')) AS total,
       pg_size_pretty(pg_table_size('incendios.registros')) AS tabla_y_toast,
       pg_size_pretty(pg_indexes_size('incendios.registros')) AS indices;

SELECT ST_SRID(geom) AS srid, count(*) AS geometries
FROM incendios.registros WHERE geom IS NOT NULL GROUP BY ST_SRID(geom) ORDER BY srid;

EXPLAIN (ANALYZE, BUFFERS)
SELECT datos FROM incendios.registros
WHERE tipo = 'PuntoCalorDetectado' ORDER BY fecha DESC, id LIMIT 100;

EXPLAIN (ANALYZE, BUFFERS)
SELECT datos FROM incendios.registros
WHERE tipo = 'PuntoCalorDetectado'
  AND ST_Intersects(geom, ST_MakeEnvelope(-82, -19, -68, 0, 4326))
ORDER BY fecha DESC, id LIMIT 100;
