ALTER TABLE usuarios ADD COLUMN token_version BIGINT NOT NULL DEFAULT 0;

CREATE TABLE intentos_login (
    origen TEXT NOT NULL,
    ventana BIGINT NOT NULL,
    intentos INTEGER NOT NULL,
    expira_en TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (origen, ventana)
);
CREATE INDEX intentos_login_expira ON intentos_login(expira_en);
