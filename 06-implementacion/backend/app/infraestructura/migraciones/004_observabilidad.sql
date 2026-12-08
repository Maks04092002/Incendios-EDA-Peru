ALTER TABLE entregas ADD COLUMN encolada_en TIMESTAMPTZ;
UPDATE entregas SET encolada_en = (datos->>'ocurrido_en')::timestamptz
WHERE encolada_en IS NULL;
ALTER TABLE entregas ALTER COLUMN encolada_en SET DEFAULT clock_timestamp();
ALTER TABLE entregas ALTER COLUMN encolada_en SET NOT NULL;

CREATE TABLE eda_resultados_consumo (
    consumidor TEXT NOT NULL,
    evento_id TEXT NOT NULL,
    correlacion_id TEXT NOT NULL,
    resultado TEXT NOT NULL,
    veces INTEGER NOT NULL DEFAULT 1,
    ultima_vez TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (consumidor, evento_id, resultado)
);


CREATE TABLE eda_relay_heartbeat (
    id INTEGER PRIMARY KEY CHECK (id=1),
    vista_en TIMESTAMPTZ NOT NULL
);
