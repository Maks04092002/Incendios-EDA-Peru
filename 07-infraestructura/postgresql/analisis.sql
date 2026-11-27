-- Consultas de lectura: no elimina ni modifica registros de la aplicación.
SELECT version(), PostGIS_Version();
SELECT tipo, count(*) AS cantidad FROM incendios.registros GROUP BY tipo ORDER BY tipo;
SELECT count(*) AS total, count(DISTINCT id) AS unicos FROM incendios.registros WHERE tipo='PuntoCalorDetectado';
SELECT indexname, indexdef FROM pg_indexes WHERE schemaname='incendios' AND tablename='registros' ORDER BY indexname;
SELECT pg_size_pretty(pg_total_relation_size('incendios.registros')) AS tamano_total;
EXPLAIN (ANALYZE, BUFFERS) SELECT datos FROM incendios.registros WHERE tipo='PuntoCalorDetectado' ORDER BY fecha DESC,id LIMIT 100;
EXPLAIN (ANALYZE, BUFFERS) SELECT datos FROM incendios.registros WHERE tipo='PuntoCalorDetectado' AND ST_Intersects(geom,ST_MakeEnvelope(-82,-19,-68,0,4326)) ORDER BY fecha DESC,id LIMIT 100;
SELECT id, ST_AsText(geom), ST_SRID(geom) FROM incendios.registros WHERE tipo='PuntoCalorDetectado' LIMIT 5;
