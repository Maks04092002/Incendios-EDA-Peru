-- Solo para el servicio efímero de PostGIS del trabajo CI.
DO $$
BEGIN
  IF current_database() <> 'incendios_ci' OR to_regclass('ci_api.registros') IS NULL THEN
    RAISE EXCEPTION 'Se requiere la base aislada incendios_ci y el esquema ci_api';
  END IF;
END $$;
SET TIME ZONE 'UTC';

INSERT INTO ci_api.registros (tipo, id, punto_id, fecha, lat, lon, fuente, datos)
SELECT 'PuntoCalorDetectado', md5('ci-carga-' || n), md5('ci-carga-' || n),
       timestamptz '2026-01-01 00:00:00+00' + n * interval '1 minute',
       -15.0 + (n % 100) / 100.0, -75.0 + (n % 100) / 100.0, 'FIXTURE_DEMO',
       jsonb_build_object('id', md5('ci-carga-' || n),
         'latitud', -15.0 + (n % 100) / 100.0, 'longitud', -75.0 + (n % 100) / 100.0,
         'fecha', to_char(timestamptz '2026-01-01 00:00:00+00' + n * interval '1 minute',
                          'YYYY-MM-DD"T"HH24:MI:SS') || '+00:00',
         'fuente', 'FIXTURE_DEMO', 'producto', 'CARGA_CI', 'confianza', NULL,
         'brillo', NULL, 'frp', NULL, 'original', '{}'::jsonb)
FROM generate_series(1, 5000) AS n
ON CONFLICT (tipo, id) DO NOTHING;

ANALYZE ci_api.registros;
SELECT count(*) AS puntos_sinteticos_ci FROM ci_api.registros
  WHERE tipo = 'PuntoCalorDetectado' AND datos->>'producto' = 'CARGA_CI';
DO $$
BEGIN
  IF (SELECT count(*) FROM ci_api.registros WHERE tipo = 'PuntoCalorDetectado'
      AND datos->>'producto' = 'CARGA_CI') <> 5000 THEN
    RAISE EXCEPTION 'El conjunto sintético no contiene 5000 puntos';
  END IF;
END $$;
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
  SELECT id, punto_id, fecha, datos FROM ci_api.registros
  WHERE tipo = 'PuntoCalorDetectado' ORDER BY fecha DESC, id LIMIT 100 OFFSET 0;

EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
  SELECT id, punto_id, fecha, datos FROM ci_api.registros
  WHERE tipo = 'PuntoCalorDetectado'
    AND ST_Intersects(geom, ST_MakeEnvelope(-74.95, -14.95, -74.90, -14.90, 4326))
  ORDER BY fecha DESC, id LIMIT 100 OFFSET 0;
