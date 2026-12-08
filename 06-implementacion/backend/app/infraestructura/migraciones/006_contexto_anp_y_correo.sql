CREATE TABLE anp_version (
    version TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    fuente TEXT NOT NULL,
    url TEXT NOT NULL,
    licencia TEXT NOT NULL,
    alcance TEXT NOT NULL,
    fecha_corte DATE,
    fecha_descarga DATE NOT NULL,
    activa BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE UNIQUE INDEX anp_version_activa ON anp_version (activa) WHERE activa;

CREATE TABLE anp_geometria (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version TEXT NOT NULL REFERENCES anp_version(version),
    codigo TEXT NOT NULL,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL,
    geom geometry(MultiPolygon,4326) NOT NULL,
    CHECK (NOT ST_IsEmpty(geom) AND ST_IsValid(geom)
       AND ST_Covers(ST_MakeEnvelope(-180,-90,180,90,4326), geom))
);
CREATE INDEX anp_geometria_version ON anp_geometria(version);
CREATE INDEX anp_geometria_gist ON anp_geometria USING gist(geom);

CREATE TABLE notificacion_correo (
    alerta_id TEXT NOT NULL,
    destino_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE',
    intentos SMALLINT NOT NULL DEFAULT 0 CHECK (intentos BETWEEN 0 AND 3),
    siguiente TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    lease UUID,
    lease_hasta TIMESTAMPTZ,
    ultimo_codigo TEXT,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (alerta_id, destino_id),
    CHECK (estado IN ('PENDIENTE','REINTENTAR','EN_CURSO','ACEPTADO_PROVEEDOR','INCIERTO','FALLIDO'))
);
CREATE INDEX notificacion_correo_pendiente ON notificacion_correo (siguiente)
    WHERE estado IN ('PENDIENTE','REINTENTAR');
CREATE INDEX notificacion_correo_lease ON notificacion_correo (lease_hasta)
    WHERE estado = 'EN_CURSO';
