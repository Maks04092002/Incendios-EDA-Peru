"""Solicitudes durables por alerta y destino; un envío ambiguo requiere conciliación."""
from uuid import uuid4

from psycopg.types.json import Jsonb

from app.dominio.modelos import identidad


class ColaCorreo:
    def __init__(self, repo, destinos):
        self.repo = repo
        self.destinos = {identidad('SMTP', destino): destino for destino in destinos}

    def notificar(self, alerta):
        # Se usa solo el canal de ensayo del dominio. PANEL jamás habilita este transporte.
        if alerta['canal'] != 'SIMULADO':
            return
        campos = ('id', 'punto_id', 'evaluacion_id', 'fecha', 'latitud', 'longitud', 'nivel')
        datos = Jsonb({campo: alerta[campo] for campo in campos})
        with self.repo.conexion() as db:
            with db.cursor() as cursor:
                cursor.executemany(
                    '''INSERT INTO notificacion_correo(alerta_id,destino_id,payload)
                       VALUES (%s,%s,%s) ON CONFLICT DO NOTHING''',
                    [(alerta['id'], destino_id, datos) for destino_id in self.destinos],
                )

    def _reservar(self, lease):
        with self.repo.conexion() as db:
            db.execute("""UPDATE notificacion_correo
                          SET estado='INCIERTO', lease=NULL, lease_hasta=NULL,
                              ultimo_codigo='RESERVA_VENCIDA', actualizado_en=clock_timestamp()
                          WHERE estado='EN_CURSO' AND lease_hasta<=statement_timestamp()""")
            return db.execute("""
                WITH siguiente AS (
                    SELECT alerta_id,destino_id FROM notificacion_correo
                    WHERE estado IN ('PENDIENTE','REINTENTAR') AND siguiente<=statement_timestamp()
                      AND destino_id=ANY(%s)
                    ORDER BY siguiente,alerta_id,destino_id LIMIT 1 FOR UPDATE SKIP LOCKED
                )
                UPDATE notificacion_correo n SET estado='EN_CURSO', intentos=intentos+1,
                    lease=%s, lease_hasta=clock_timestamp()+interval '90 seconds',
                    actualizado_en=clock_timestamp()
                FROM siguiente s WHERE n.alerta_id=s.alerta_id AND n.destino_id=s.destino_id
                RETURNING n.alerta_id,n.destino_id,n.intentos,n.payload
                """, (list(self.destinos), lease)).fetchone()

    def procesar_uno(self, transporte):
        lease = uuid4()
        fila = self._reservar(lease)
        if fila is None:
            return False
        destino = self.destinos[fila['destino_id']]
        clave = identidad(fila['alerta_id'], fila['destino_id'])
        resultado = transporte.enviar(fila['payload'], destino, clave)
        estado = resultado.estado
        if estado == 'REINTENTAR' and fila['intentos'] == 3:
            estado = 'FALLIDO'
        with self.repo.conexion() as db:
            db.execute("""UPDATE notificacion_correo SET estado=%s, ultimo_codigo=%s,
                              siguiente=clock_timestamp()+%s*interval '1 second',
                              lease=NULL, lease_hasta=NULL, actualizado_en=clock_timestamp()
                          WHERE alerta_id=%s AND destino_id=%s AND lease=%s AND estado='EN_CURSO'""",
                       (estado, resultado.codigo, 15 * fila['intentos'],
                        fila['alerta_id'], fila['destino_id'], lease))
        return True

    def resumen(self):
        with self.repo.conexion() as db:
            return {r['estado']: r['cantidad'] for r in db.execute(
                'SELECT estado,count(*) AS cantidad FROM notificacion_correo GROUP BY estado')}
