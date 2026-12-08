"""Prepare application privileges after schema migrations."""
from psycopg import sql


_PERMISOS = {
    'registros': 'SELECT, INSERT',
    'notificaciones': 'SELECT, INSERT',
    'usuarios': 'SELECT, INSERT, UPDATE',
    'auditoria': 'SELECT, INSERT',
    'configuracion': 'SELECT, UPDATE',
    'vigilancia_fuentes': 'SELECT, INSERT, UPDATE',
    'entregas': 'SELECT, INSERT, UPDATE',
    'decisiones_eda': 'SELECT, INSERT',
    'outbox_eda': 'SELECT, INSERT, UPDATE',
    'eda_resultados_consumo': 'SELECT, INSERT, UPDATE',
    'eda_relay_heartbeat': 'SELECT, INSERT, UPDATE',
    'anp_version': 'SELECT',
    'anp_geometria': 'SELECT',
    'notificacion_correo': 'SELECT, INSERT, UPDATE',
    'intentos_login': 'SELECT, INSERT, UPDATE, DELETE',
}


def permisos_runtime(repo, rol):
    role = sql.Identifier(rol)
    schema = sql.Identifier(repo.schema)
    with repo.conexion() as db:
        db.execute(sql.SQL('REVOKE ALL ON SCHEMA {} FROM {}').format(schema, role))
        db.execute(sql.SQL('GRANT USAGE ON SCHEMA {} TO {}').format(schema, role))
        for tabla, permisos in _PERMISOS.items():
            objeto = sql.Identifier(repo.schema, tabla)
            db.execute(sql.SQL('REVOKE ALL ON TABLE {} FROM {}').format(objeto, role))
            db.execute(sql.SQL('GRANT {} ON TABLE {} TO {}').format(sql.SQL(permisos), objeto, role))
        db.execute(sql.SQL('GRANT USAGE ON ALL SEQUENCES IN SCHEMA {} TO {}').format(schema, role))
