ALTER TABLE vigilancia_fuentes DROP CONSTRAINT vigilancia_fuentes_estado_check;
ALTER TABLE vigilancia_fuentes ADD CONSTRAINT vigilancia_fuentes_estado_check
    CHECK (estado IN ('pendiente', 'actualizando', 'disponible', 'error'));
