"""Persistencia definitiva en PostgreSQL + PostGIS. Sin motor alternativo."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from datetime import datetime, timezone
import os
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
        self._transaccion_local = ContextVar('transaccion_local', default=None)
        self.pool = None
        maximo = int(os.getenv('DB_POOL_MAX', '0'))
        if not 0 <= maximo <= 16:
            raise ValueError('DB_POOL_MAX debe estar entre 0 y 16')
        if migrar:
            self.migrar()
        if maximo:
            from psycopg.rows import dict_row
            from psycopg_pool import ConnectionPool
            self.pool = ConnectionPool(
                self.dsn, kwargs={'row_factory': dict_row, 'connect_timeout': 4},
                min_size=0, max_size=maximo, max_waiting=32, timeout=2,
                max_idle=60, num_workers=2, check=ConnectionPool.check_connection,
                open=True, name='eda-runtime',
            )

    def cerrar(self):
        if self.pool is not None:
            self.pool.close(timeout=5)

    @contextmanager
    def conexion(self):
        activa = self._transaccion_local.get()
        if activa is not None:
            with activa.transaction():
                yield activa
            return
        import psycopg
        from psycopg import sql
        from psycopg.rows import dict_row
        conexion = (self.pool.connection() if self.pool is not None
                    else psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5))
        with conexion as db:
            db.execute(sql.SQL('SET LOCAL search_path TO {}, public').format(sql.Identifier(self.schema)))
            db.execute("SET LOCAL TIME ZONE 'UTC'")
            yield db

    @contextmanager
    def transaccion_entrega(self):
        """Mantiene el bloqueo, los efectos y el ACK SQL en una transacción."""
        with self.conexion() as db:
            token = self._transaccion_local.set(db)
            try:
                yield db
            finally:
                self._transaccion_local.reset(token)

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
        query = 'SELECT id,punto_id,fecha,datos FROM registros WHERE ' + ' AND '.join(condiciones)
        pagina = query + ' ORDER BY fecha DESC,id LIMIT %s OFFSET %s'
        params.extend([limite, offset])
        with self.conexion() as db:
            if tipo == DETECTADO:
                return [r['datos'] for r in db.execute(pagina, params)]
            notificaciones = tipo == ALERTA
            columnas = ',n.alerta_id,n.estado,n.mensaje,n.fecha AS notificada' if notificaciones else ''
            join = ' LEFT JOIN notificaciones n ON n.alerta_id=pag.id' if notificaciones else ''
            filas = db.execute(
                'SELECT pag.datos,p.id IS NOT NULL AS punto_registrado' + columnas +
                ' FROM (' + pagina + ') pag LEFT JOIN registros p ON p.tipo=%s AND p.id=pag.punto_id' +
                join + ' ORDER BY pag.fecha DESC,pag.id', (*params, DETECTADO))
            resultado = []
            for fila in filas:
                datos = {**fila['datos'], 'punto_registrado': fila['punto_registrado']}
                if notificaciones and fila['alerta_id'] is not None:
                    datos.update(estado=fila['estado'], mensaje=fila['mensaje'],
                                 fecha_notificacion=_iso(fila['notificada']))
                resultado.append(datos)
            return resultado

    def obtener(self,tipo,id):
        with self.conexion() as db:
            row=db.execute('SELECT datos FROM registros WHERE tipo=%s AND id=%s',(tipo,id)).fetchone()
            return self._completar(db,tipo,row['datos']) if row else None

    def configuracion(self):
        with self.conexion() as db: return {'alertas_demo':db.execute('SELECT alertas_demo FROM configuracion WHERE id=1').fetchone()['alertas_demo']}

    def actualizar_config(self,actor,enabled):
        with self.conexion() as db:
            fila = db.execute(
                'UPDATE configuracion SET alertas_demo=%s, revision=revision+1 '
                'WHERE id=1 RETURNING alertas_demo', (enabled,),
            ).fetchone()
            self._auditar(db,actor,'configuracion.actualizar','alertas_demo')
        return fila

    def _auditar(self,db,actor,accion,objetivo):
        db.execute('INSERT INTO auditoria(actor,accion,objetivo,fecha) VALUES(%s,%s,%s,%s)',(actor,accion,objetivo,datetime.fromisoformat(ahora())))

    def usuario(self,nombre):
        with self.conexion() as db: return db.execute('SELECT * FROM usuarios WHERE usuario=%s',(nombre,)).fetchone()

    def sesion_usuario(self, nombre):
        with self.conexion() as db:
            return db.execute(
                'SELECT usuario,rol,activo,token_version FROM usuarios WHERE usuario=%s',
                (nombre,),
            ).fetchone()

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
            r = db.execute(
                'UPDATE usuarios SET rol=%s, activo=%s, '
                'token_version=token_version+(rol<>%s OR activo<>%s)::int WHERE usuario=%s',
                (rol, activo, rol, activo, nombre),
            )
            if not r.rowcount: return False
            self._auditar(db,actor,'usuario.actualizar',nombre); return True

    def revocar_sesiones(self, actor, nombre):
        with self.conexion() as db:
            fila = db.execute(
                'UPDATE usuarios SET token_version=token_version+1 WHERE usuario=%s RETURNING token_version',
                (nombre,),
            ).fetchone()
            if fila is None:
                return False
            self._auditar(db, actor, 'usuario.revocar_sesiones', nombre)
            return True

    def restablecer_clave(self, actor, nombre, hashed):
        with self.conexion() as db:
            fila = db.execute(
                'UPDATE usuarios SET hash=%s, token_version=token_version+1 '
                'WHERE usuario=%s RETURNING usuario',
                (hashed, nombre),
            ).fetchone()
            if fila is None:
                return False
            self._auditar(db, actor, 'usuario.restablecer_clave', nombre)
            return True

    def cambiar_clave(self, nombre, hash_actual, hash_nuevo):
        with self.conexion() as db:
            fila = db.execute(
                'UPDATE usuarios SET hash=%s, token_version=token_version+1 '
                'WHERE usuario=%s AND hash=%s RETURNING usuario',
                (hash_nuevo, nombre, hash_actual),
            ).fetchone()
            if fila is None:
                return False
            self._auditar(db, nombre, 'usuario.cambiar_clave', nombre)
            return True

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
                    UPDATE vigilancia_fuentes SET estado = %s, proxima_consulta = %s
                    WHERE fuente = %s AND ultima_consulta = %s
                """, (estado, proxima, fuente, inicio))

    def salud(self):
        try:
            with self.conexion() as db: return bool(db.execute('SELECT PostGIS_Version() AS version').fetchone()['version'])
        except Exception: return False
