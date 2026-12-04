CREATE TABLE vigilancia_fuentes (
    fuente TEXT PRIMARY KEY,
    estado TEXT NOT NULL CHECK (estado IN ('actualizando', 'disponible', 'error')),
    ultima_consulta TIMESTAMPTZ NOT NULL,
    ultima_actualizacion TIMESTAMPTZ,
    proxima_consulta TIMESTAMPTZ NOT NULL,
    datos JSONB
);
