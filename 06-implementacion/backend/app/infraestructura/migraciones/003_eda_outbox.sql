ALTER TABLE configuracion ADD COLUMN revision BIGINT NOT NULL DEFAULT 0;

CREATE TABLE decisiones_eda (
    evento_entrada TEXT NOT NULL,
    revision TEXT NOT NULL,
    punto_id TEXT NOT NULL,
    regla TEXT,
    configuracion JSONB NOT NULL,
    evaluacion_id TEXT,
    resultado JSONB,
    referencias_historicas JSONB NOT NULL DEFAULT '[]',
    actor TEXT,
    motivo TEXT,
    creada_en TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (evento_entrada, revision)
);

CREATE TABLE outbox_eda (
    secuencia BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    evento_id TEXT NOT NULL UNIQUE,
    evento_entrada TEXT NOT NULL,
    revision TEXT NOT NULL,
    payload JSONB NOT NULL,
    creada_en TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    disponible_en TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    publicado_en TIMESTAMPTZ,
    intentos INTEGER NOT NULL DEFAULT 0,
    ultimo_error TEXT,
    lease UUID,
    lease_hasta TIMESTAMPTZ,
    FOREIGN KEY (evento_entrada, revision) REFERENCES decisiones_eda(evento_entrada, revision)
);
CREATE INDEX outbox_eda_pendiente ON outbox_eda(disponible_en, secuencia)
    WHERE publicado_en IS NULL;
CREATE INDEX outbox_eda_decision ON outbox_eda(evento_entrada, revision, secuencia)
    WHERE publicado_en IS NULL;
