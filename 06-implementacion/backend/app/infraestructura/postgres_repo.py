"""Persistencia definitiva en PostgreSQL + PostGIS. Sin motor alternativo."""
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
import re
from app.dominio.modelos import DETECTADO, ALERTA, ahora


def _iso(fecha):
    return fecha.astimezone(timezone.utc).isoformat() if isinstance(fecha, datetime) else fecha


class PostgresRepository:
    def __init__(self, dsn, schema='incendios', migrar=True):
        if not dsn:
            raise RuntimeError('Configura DATABASE_URL para PostgreSQL/PostGIS')
        if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}', schema):
            raise ValueError('Nombre de esquema inválido')
        self.dsn, self.schema = dsn, schema
        if migrar:
            self.migrar()

    @contextmanager
    def conexion(self):
        import psycopg
        from psycopg import sql
        from psycopg.rows import dict_row
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as db:
            db.execute(sql.SQL('SET LOCAL search_path TO {}, public').format(sql.Identifier(self.schema)))
            db.execute("SET LOCAL TIME ZONE 'UTC'")
            yield db

    def migrar(self):
        from psycopg import sql
        with self.conexion() as db:
            # Serializa inicialización concurrente de API y workers en este esquema.
            db.execute('SELECT pg_advisory_xact_lock(hashtext(%s)::bigint)', ('incendios:migraciones:'+self.schema,))
            if not db.execute("SELECT 1 FROM pg_extension WHERE extname='postgis'").fetchone():
                raise RuntimeError('PostGIS no está habilitado: solicita CREATE EXTENSION postgis al administrador de la base')
            db.execute(sql.SQL('CREATE SCHEMA IF NOT EXISTS {}').format(sql.Identifier(self.schema)))
            db.execute('CREATE TABLE IF NOT EXISTS schema_migrations(version TEXT PRIMARY KEY, aplicada TIMESTAMPTZ NOT NULL DEFAULT now())')
            for archivo in sorted(Path(__file__).with_name('migraciones').glob('*.sql')):
                if not db.execute('SELECT 1 FROM schema_migrations WHERE version=%s',(archivo.name,)).fetchone():
                    db.execute(archivo.read_text(encoding='utf-8'))
                    db.execute('INSERT INTO schema_migrations(version) VALUES(%s)',(archivo.name,))

    def guardar_evento(self, evento):
        from psycopg.types.json import Jsonb
        p=evento.datos
        with self.conexion() as db:
            db.execute('INSERT INTO registros(tipo,id,punto_id,fecha,lat,lon,fuente,datos) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(tipo,id) DO NOTHING',(evento.tipo,p['id'],evento.correlacion_id,datetime.fromisoformat(p['fecha']),p['latitud'],p['longitud'],p.get('fuente'),Jsonb(p)))

    def _completar(self, db, tipo, datos):
        if tipo == ALERTA:
            row=db.execute('SELECT estado,mensaje,fecha FROM notificaciones WHERE alerta_id=%s',(datos['id'],)).fetchone()
            if row: datos={**datos,'estado':row['estado'],'mensaje':row['mensaje'],'fecha_notificacion':_iso(row['fecha'])}
        if tipo != DETECTADO:
            datos['punto_registrado']=bool(db.execute('SELECT 1 FROM registros WHERE tipo=%s AND id=%s',(DETECTADO,datos['punto_id'])).fetchone())
        return datos

    def consultar(self,tipo,filtros,limite=100,offset=0):
        condiciones,params=['tipo=%s'],[tipo]
        for clave,sql in [('desde','fecha>=%s'),('hasta','fecha<=%s'),('fuente','fuente=%s'),('punto_id','punto_id=%s')]:
            if filtros.get(clave) is not None:
                condiciones.append(sql); params.append(datetime.fromisoformat(filtros[clave]) if clave in ('desde','hasta') else filtros[clave])
        # PostGIS usa X=longitud, Y=latitud. GiST acelera ST_Intersects.
        if any(filtros.get(k) is not None for k in ('sur','norte','oeste','este')):
            limites=[filtros.get(k) if filtros.get(k) is not None else v for k,v in [('oeste',-180),('sur',-90),('este',180),('norte',90)]]
            oeste,sur,este,norte=limites
            if oeste==este or sur==norte:
                # Extensión degenerada: conservar semántica inclusiva sin polígono inválido.
                condiciones.extend(['lon BETWEEN %s AND %s','lat BETWEEN %s AND %s']); params.extend([oeste,este,sur,norte])
            else:
                condiciones.append('ST_Intersects(geom,ST_MakeEnvelope(%s,%s,%s,%s,4326))'); params.extend(limites)
        if filtros.get('punto_ids'):
            condiciones.append('punto_id = ANY(%s)'); params.append(list(filtros['punto_ids']))
        query='SELECT datos FROM registros WHERE '+' AND '.join(condiciones)+' ORDER BY fecha DESC,id LIMIT %s OFFSET %s'
        with self.conexion() as db:
            return [self._completar(db,tipo,r['datos']) for r in db.execute(query,(*params,limite,offset))]

    def obtener(self,tipo,id):
        with self.conexion() as db:
            row=db.execute('SELECT datos FROM registros WHERE tipo=%s AND id=%s',(tipo,id)).fetchone()
            return self._completar(db,tipo,row['datos']) if row else None

    def configuracion(self):
        with self.conexion() as db: return {'alertas_demo':db.execute('SELECT alertas_demo FROM configuracion WHERE id=1').fetchone()['alertas_demo']}

    def actualizar_config(self,actor,enabled):
        with self.conexion() as db:
            db.execute('UPDATE configuracion SET alertas_demo=%s WHERE id=1',(enabled,)); self._auditar(db,actor,'configuracion.actualizar','alertas_demo')
        return self.configuracion()

    def _auditar(self,db,actor,accion,objetivo):
        db.execute('INSERT INTO auditoria(actor,accion,objetivo,fecha) VALUES(%s,%s,%s,%s)',(actor,accion,objetivo,datetime.fromisoformat(ahora())))

    def usuario(self,nombre):
        with self.conexion() as db: return db.execute('SELECT * FROM usuarios WHERE usuario=%s',(nombre,)).fetchone()

    def crear_usuario(self,nombre,hashed,rol,actor=None,inicial=False):
        from psycopg.errors import UniqueViolation
        from app.aplicacion.puertos import UsuarioExistente
        try:
            with self.conexion() as db:
                query='INSERT INTO usuarios(usuario,hash,rol) VALUES(%s,%s,%s)'
                db.execute(query+(' ON CONFLICT(usuario) DO NOTHING' if inicial else ''),(nombre,hashed,rol))
                if not inicial: self._auditar(db,actor,'usuario.crear',nombre)
        except UniqueViolation as exc: raise UsuarioExistente(nombre) from exc

    def listar_usuarios(self):
        with self.conexion() as db: return db.execute('SELECT usuario,rol,activo FROM usuarios ORDER BY usuario').fetchall()

    def editar_usuario(self,actor,nombre,rol,activo):
        if actor==nombre and (rol!='admin' or not activo): raise ValueError('No se permite desactivar o degradar la propia cuenta administrativa')
        with self.conexion() as db:
            r=db.execute('UPDATE usuarios SET rol=%s,activo=%s WHERE usuario=%s',(rol,activo,nombre))
            if not r.rowcount: return False
            self._auditar(db,actor,'usuario.actualizar',nombre); return True

    def auditoria(self):
        with self.conexion() as db: return [{**r,'fecha':_iso(r['fecha'])} for r in db.execute('SELECT * FROM auditoria ORDER BY id DESC LIMIT 100')]

    def estado_notificaciones(self,alerta):
        with self.conexion() as db:
            db.execute('INSERT INTO notificaciones VALUES(%s,%s,%s,%s) ON CONFLICT(alerta_id) DO NOTHING',(alerta['id'],'SIMULADA',f"DEMO: {alerta['nivel']} · {alerta['latitud']}, {alerta['longitud']} · {alerta['fecha']}. {alerta['advertencia']}",datetime.fromisoformat(ahora())))
        return 'SIMULADA'

    @contextmanager
    def bloqueo_vigilancia(self, fuente):
        import psycopg
        # El bloqueo vive en esta sesión. No se mantiene una transacción abierta
        # mientras se consulta la fuente o se confirma la publicación al broker.
        llave = f'incendios:vigilancia:{self.schema}:{fuente}'
        with psycopg.connect(self.dsn, autocommit=True, connect_timeout=5) as db:
            adquirido, = db.execute(
                'SELECT pg_try_advisory_lock(hashtextextended(%s, 0))', (llave,)
            ).fetchone()
            yield adquirido

    def fuentes_vigilancia(self):
        with self.conexion() as db:
            filas = db.execute('SELECT * FROM vigilancia_fuentes').fetchall()
            return {fila['fuente']: fila for fila in filas}

    def iniciar_consulta_vigilancia(self, fuente, inicio, proxima):
        with self.conexion() as db:
            cambio = db.execute("""
                INSERT INTO vigilancia_fuentes(fuente, estado, ultima_consulta, proxima_consulta)
                VALUES (%s, 'actualizando', %s, %s)
                ON CONFLICT(fuente) DO UPDATE SET estado = 'actualizando',
                    ultima_consulta = EXCLUDED.ultima_consulta,
                    proxima_consulta = EXCLUDED.proxima_consulta
                WHERE vigilancia_fuentes.proxima_consulta <= EXCLUDED.ultima_consulta
            """, (fuente, inicio, proxima))
            return cambio.rowcount == 1

    def finalizar_consulta_vigilancia(self, fuente, inicio, fin, proxima, estado, datos):
        from psycopg.types.json import Jsonb
        with self.conexion() as db:
            if estado == 'disponible':
                db.execute("""
                    UPDATE vigilancia_fuentes SET estado = 'disponible',
                        ultima_actualizacion = %s, proxima_consulta = %s, datos = %s
                    WHERE fuente = %s AND ultima_consulta = %s
                """, (fin, proxima, Jsonb(datos), fuente, inicio))
            else:
                db.execute("""
                    UPDATE vigilancia_fuentes SET estado = 'error', proxima_consulta = %s
                    WHERE fuente = %s AND ultima_consulta = %s
                """, (proxima, fuente, inicio))

    def salud(self):
        try:
            with self.conexion() as db: return bool(db.execute('SELECT PostGIS_Version() AS version').fetchone()['version'])
        except Exception: return False
