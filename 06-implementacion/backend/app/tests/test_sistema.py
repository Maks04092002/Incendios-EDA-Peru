import time, os, uuid
from dataclasses import asdict
import pytest
from fastapi.testclient import TestClient
from app.adaptadores.api import crear_app
from app.infraestructura.composicion import construir
from app.dominio.modelos import Observacion, Evento, DETECTADO,EVALUADO,ALERTA
from app.dominio.estrategias import EstrategiaExperimental
from app.aplicacion.casos_uso import IngestaSatelitalUseCase
from app.adaptadores.fuentes import FixtureSatelitalAdapter

@pytest.fixture
def sistema_pg(monkeypatch):
    dsn=os.getenv('TEST_DATABASE_URL')
    if not dsn: pytest.skip('Configura TEST_DATABASE_URL para las pruebas de integración PostGIS')
    import psycopg
    from psycopg import sql
    schema='test_'+uuid.uuid4().hex
    monkeypatch.setenv('DB_AUTO_MIGRATE','1')
    try:
        s=construir(dsn,admin_password='Prueba-local-2026',jwt_secret='solo-pruebas-'+'x'*40,modo='local',schema=schema)
        yield s
    finally:
        # Solo se elimina el esquema temporal creado por esta prueba, nunca los datos de la aplicación.
        with psycopg.connect(dsn) as db:
            db.execute(sql.SQL('DROP SCHEMA IF EXISTS {} CASCADE').format(sql.Identifier(schema)))

@pytest.fixture
def entorno(sistema_pg):
    s=sistema_pg
    with TestClient(crear_app(s)) as c:
        r=c.post('/api/auth/login',json={'usuario':'admin','password':'Prueba-local-2026'})
        assert r.status_code==200
        yield c,s,{'Authorization':'Bearer '+r.json()['access_token']}

def esperar(s):
    for _ in range(100):
        estado=s.broker.resumen()
        if not estado.get('PENDIENTE'): return estado
        time.sleep(.05)
    raise AssertionError('Cola no terminó')

def cargar(c,s,h,alertas=True):
    if alertas: assert c.patch('/api/admin/configuracion',headers=h,json={'alertas_demo':True}).status_code==200
    r=c.post('/api/ingesta',headers=h,json={'fuente':'demo'})
    assert r.status_code==202 and r.json()['publicados']==4 and r.json()['rechazados']==1
    assert not esperar(s).get('FALLIDO')

@pytest.mark.parametrize('lat,lon',[(91,0),(0,181),(float('nan'),0)])
def test_coordenadas_invalidas(lat,lon):
    f=FixtureSatelitalAdapter().obtener(1)[0]; f.update(latitude=lat,longitude=lon)
    with pytest.raises(ValueError): Observacion.normalizar(f,'FIXTURE_DEMO','VIIRS_DEMO')

def test_identidad_y_faltantes():
    f=FixtureSatelitalAdapter().obtener(1)[0]; a=Observacion.normalizar(f,'FIXTURE_DEMO','VIIRS_DEMO'); b=Observacion.normalizar(f,'FIXTURE_DEMO','VIIRS_DEMO')
    assert a.id==b.id and a.fecha.endswith('+00:00')
    assert Evento.desde_dict(asdict(Evento.crear(DETECTADO,a.id,a.datos()))).datos==a.datos()
    del f['acq_date']
    with pytest.raises(KeyError): Observacion.normalizar(f,'FIXTURE_DEMO','VIIRS_DEMO')

def test_publicacion_fallida():
    class Fallo:
        def publicar(self,e): raise RuntimeError('offline')
    r=IngestaSatelitalUseCase(FixtureSatelitalAdapter(),Fallo()).ejecutar()
    assert r['publicados']==0 and r['fallos_publicacion']==4

def test_flujo_eda_y_deduplicacion(entorno):
    c,s,h=entorno; cargar(c,s,h); cargar(c,s,h)
    puntos=c.get('/api/puntos-calor',headers=h).json(); ev=c.get('/api/evaluaciones',headers=h).json(); al=c.get('/api/alertas',headers=h).json()
    assert len(puntos)==4 and len(ev)==4 and len(al)==1
    assert al[0]['estado']=='SIMULADA' and al[0]['punto_registrado'] and 'no confirma' in al[0]['mensaje']
    assert any(x['estado']=='NO_EVALUADO' and x['nivel'] is None for x in ev)
    assert s.broker.resumen()=={'PROCESADO':14}

def test_vigilancia_autenticada_y_exclusion_entre_replicas(entorno):
    from datetime import datetime, timedelta, timezone
    from app.infraestructura.vigilancia import Vigilancia

    cliente, sistema, credenciales = entorno
    assert cliente.get('/api/vigilancia').status_code == 401
    respuesta = cliente.get('/api/vigilancia', headers=credenciales)
    assert respuesta.status_code == 200
    assert respuesta.json()['fuentes']['serfor']['estado'] == 'deshabilitada'

    hoy = datetime(2026, 12, 3, tzinfo=timezone.utc)
    primera = Vigilancia(sistema, habilitada=True, reloj=lambda: hoy)
    segunda = Vigilancia(sistema, habilitada=True, reloj=lambda: hoy)
    llamadas = []

    def obtener_focos():
        segunda.consultar_si_corresponde('serfor')
        llamadas.append('serfor')
        return {'publicados': 2}

    programa = (timedelta(minutes=15), obtener_focos)
    primera.fuentes['serfor'] = segunda.fuentes['serfor'] = programa
    primera.consultar_si_corresponde('serfor')
    segunda.consultar_si_corresponde('serfor')
    assert llamadas == ['serfor']
    estado = segunda.estado()['fuentes']['serfor']
    assert estado['estado'] == 'disponible'
    assert estado['ultima_actualizacion'] == hoy
    assert estado['proxima_consulta'] == hoy + timedelta(minutes=15)
    cliente.app.state.vigilancia = segunda
    respuesta = cliente.get('/api/vigilancia', headers=credenciales)
    assert respuesta.status_code == 200
    assert respuesta.json()['fuentes']['serfor']['estado'] == 'disponible'
    assert respuesta.json()['peligro'] is None

def test_vigilancia_conserva_snapshot_vigente_y_oculta_el_vencido(sistema_pg):
    from datetime import datetime, timedelta, timezone
    from app.infraestructura.vigilancia import Vigilancia

    fechas = [datetime(2026, 12, 3, 12, tzinfo=timezone.utc)]
    alerta = {'fuente': 'SENAMHI', 'fecha': fechas[0].isoformat(), 'limite_por_nivel': 12,
              'valido_hasta': (fechas[0] + timedelta(hours=2)).isoformat(), 'zonas': []}
    vigilancia = Vigilancia(sistema_pg, habilitada=True, reloj=lambda: fechas[0])
    vigilancia.fuentes['peligro'] = (timedelta(hours=1), lambda: alerta)
    vigilancia.consultar_si_corresponde('peligro')
    assert vigilancia.estado()['peligro'] == alerta

    def fallar():
        raise TimeoutError('fuente no disponible')

    fechas[0] += timedelta(hours=1)
    vigilancia.fuentes['peligro'] = (timedelta(hours=1), fallar)
    vigilancia.consultar_si_corresponde('peligro')
    consulta = vigilancia.estado()
    assert consulta['fuentes']['peligro']['estado'] == 'error'
    assert consulta['fuentes']['peligro']['proxima_consulta'] == fechas[0] + timedelta(minutes=5)
    assert consulta['peligro'] == alerta

    fechas[0] += timedelta(hours=1)
    assert vigilancia.estado()['peligro'] is None


def test_vigilancia_espera_boletin_vigente_sin_marcar_error(sistema_pg):
    from datetime import datetime, timedelta, timezone
    from app.adaptadores.senamhi import BoletinNoVigente
    from app.infraestructura.vigilancia import Vigilancia

    momento = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    vigilancia = Vigilancia(sistema_pg, habilitada=True, reloj=lambda: momento)

    def boletin_anterior():
        raise BoletinNoVigente('El producto aún corresponde a ayer')

    vigilancia.fuentes['peligro'] = (timedelta(hours=1), boletin_anterior)
    vigilancia.consultar_si_corresponde('peligro')
    fuente = vigilancia.estado()['fuentes']['peligro']
    assert fuente['estado'] == 'pendiente'
    assert fuente['ultima_consulta'] == momento
    assert fuente['proxima_consulta'] == momento + timedelta(hours=1)
    assert vigilancia.estado()['peligro'] is None


def test_vigilancia_registra_categoria_tls_sin_publicar_datos_de_error(sistema_pg, monkeypatch):
    import ssl
    from datetime import datetime, timedelta, timezone
    from urllib.error import URLError
    from app.infraestructura import vigilancia as modulo_vigilancia
    from app.infraestructura.vigilancia import Vigilancia

    momento = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    vigilancia = Vigilancia(sistema_pg, habilitada=True, reloj=lambda: momento)
    mensajes = []
    monkeypatch.setattr(modulo_vigilancia.log, 'warning', lambda formato, *args: mensajes.append(formato % args))

    def falla():
        raise URLError(ssl.SSLCertVerificationError('dato-privado-de-prueba'))

    vigilancia.fuentes['serfor'] = (timedelta(minutes=15), falla)
    vigilancia.consultar_si_corresponde('serfor')
    fuente = vigilancia.estado()['fuentes']['serfor']
    assert fuente['estado'] == 'error'
    assert fuente['proxima_consulta'] == momento + timedelta(minutes=5)
    assert 'categoria=certificado_tls' in mensajes[0]
    assert 'dato-privado-de-prueba' not in mensajes[0]

def test_vigilancia_nasa_programa_consultas_y_publica_revision(entorno, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from app.adaptadores.fuentes import NASAFirmsAdapter
    from app.infraestructura.vigilancia import Vigilancia

    cliente, sistema, credenciales = entorno
    momento = [datetime(2026, 12, 4, 12, tzinfo=timezone.utc)]
    monkeypatch.delenv('NASA_FIRMS_MAP_KEY', raising=False)
    sin_clave = Vigilancia(sistema, habilitada=True, reloj=lambda: momento[0])
    assert sin_clave.estado()['fuentes']['nasa']['estado'] == 'sin_configurar'
    sin_clave.consultar_si_corresponde('nasa')
    assert not sistema.repo.fuentes_vigilancia()

    consultas = []

    def obtener(adapter, dias):
        consultas.append(dias)
        assert adapter.clave == 'clave-de-prueba'
        return [
            {'latitude': -13.1, 'longitude': -74.2, 'acq_date': '2026-12-04',
             'acq_time': '1130', 'confidence': 'h'},
            {'latitude': -12.9, 'longitude': -74.3, 'acq_date': '2026-12-04',
             'acq_time': '1130', 'confidence': 'l'},
        ]

    monkeypatch.setenv('NASA_FIRMS_MAP_KEY', 'clave-de-prueba')
    monkeypatch.setattr(NASAFirmsAdapter, 'obtener', obtener)
    vigilancia = Vigilancia(sistema, habilitada=True, reloj=lambda: momento[0])
    vigilancia.consultar_si_corresponde('nasa')
    vigilancia.consultar_si_corresponde('nasa')
    assert consultas == [2]
    assert vigilancia.estado()['fuentes']['nasa']['proxima_consulta'] == momento[0] + timedelta(minutes=30)

    momento[0] += timedelta(minutes=30)
    vigilancia.consultar_si_corresponde('nasa')
    assert consultas == [2, 2]
    assert not esperar(sistema).get('FALLIDO')
    puntos = cliente.get('/api/puntos-calor?fuente=NASA_FIRMS', headers=credenciales).json()
    alertas = cliente.get('/api/alertas', headers=credenciales).json()
    assert len(puntos) == 2
    assert len(alertas) == 1
    assert alertas[0]['fuente'] == 'NASA_FIRMS'
    assert alertas[0]['nivel'] == 'REVISAR'

def test_filtros_detalle_exportacion(entorno):
    c,s,h=entorno; cargar(c,s,h,False)
    r=c.get('/api/puntos-calor',headers=h,params={'desde':'2026-11-21T00:00:00Z','hasta':'2026-11-21T23:59:59Z'})
    assert r.status_code==200 and len(r.json())==2
    assert c.get('/api/puntos-calor/'+r.json()[0]['id'],headers=h).status_code==200
    assert c.get('/api/puntos-calor/desconocido',headers=h).status_code==404
    assert c.get('/api/puntos-calor',headers=h,params={'limite':0}).status_code==422
    assert c.get('/api/puntos-calor',headers=h,params={'sur':1,'norte':-1}).status_code==422
    x=c.get('/api/puntos-calor/exportar',headers=h,params={'desde':'2026-11-21T00:00:00Z'})
    assert x.status_code==200 and len(x.text.splitlines())==4
    assert c.get('/api/capas',headers=h).json()['disponible'] is False
    assert c.get('/api/alertas',headers=h).json()==[]

def test_autorizacion_y_auditoria(entorno):
    c,s,h=entorno
    assert c.get('/api/puntos-calor').status_code==401
    assert c.post('/api/auth/login',json={'usuario':'admin','password':'mal'}).status_code==401
    assert c.post('/api/admin/usuarios',headers=h,json={'usuario':'analista','password':'Prueba-local-123','rol':'analista'}).status_code==201
    token=c.post('/api/auth/login',json={'usuario':'analista','password':'Prueba-local-123'}).json()['access_token']; hh={'Authorization':'Bearer '+token}
    assert c.patch('/api/admin/configuracion',headers=hh,json={'alertas_demo':True}).status_code==403
    assert c.get('/api/puntos-calor',headers=hh).status_code==200
    assert c.patch('/api/admin/configuracion',headers=h,json={'alertas_demo':'true'}).status_code==422
    assert c.patch('/api/admin/configuracion',headers=h,json={'alertas_demo':True}).status_code==200
    assert c.patch('/api/admin/usuarios/analista',headers=h,json={'rol':'analista','activo':False}).status_code==200
    assert c.get('/api/puntos-calor',headers=hh).status_code==401
    assert len(c.get('/api/admin/auditoria',headers=h).json())==3
    assert all('hash' not in u for u in c.get('/api/admin/usuarios',headers=h).json())


def test_restablecimiento_por_admin_revoca_sesiones(entorno):
    c,s,h=entorno
    assert c.post('/api/admin/usuarios',headers=h,json={
        'usuario':'analista','password':'Clave-anterior-123','rol':'analista'}).status_code==201
    vieja=c.post('/api/auth/login',json={
        'usuario':'analista','password':'Clave-anterior-123'}).json()['access_token']
    hh={'Authorization':'Bearer '+vieja}
    ruta='/api/admin/usuarios/analista/restablecer-clave'
    assert c.post(ruta,headers=hh,json={'password':'Nueva-clave-12345'}).status_code==403
    assert c.post(ruta,json={'password':'Nueva-clave-12345'}).status_code==401
    invalida=c.post(ruta,headers=h,json={'password':'corta'})
    assert invalida.status_code==422 and 'corta' not in invalida.text
    assert c.post('/api/admin/usuarios/no-existe/restablecer-clave',headers=h,
                  json={'password':'Nueva-clave-12345'}).status_code==404
    assert c.post(ruta,headers=h,json={'password':'Nueva-clave-12345'}).status_code==204
    assert c.get('/api/puntos-calor',headers=hh).status_code==401
    assert c.post('/api/auth/login',json={
        'usuario':'analista','password':'Clave-anterior-123'}).status_code==401
    assert c.post('/api/auth/login',json={
        'usuario':'analista','password':'Nueva-clave-12345'}).status_code==200
    assert any(a['accion']=='usuario.restablecer_clave' and a['objetivo']=='analista'
               for a in c.get('/api/admin/auditoria',headers=h).json())


def test_cambio_de_clave_propia_revoca_token(entorno):
    c,s,h=entorno
    ruta='/api/auth/cambiar-clave'
    fallida=c.post(ruta,headers=h,json={
        'password_actual':'no-es-la-clave','password_nueva':'Nueva-clave-12345'})
    assert fallida.status_code==401
    assert c.get('/api/puntos-calor',headers=h).status_code==200
    repetida=c.post(ruta,headers=h,json={
        'password_actual':'Prueba-local-2026','password_nueva':'Prueba-local-2026'})
    assert repetida.status_code==422
    invalida=c.post(ruta,headers=h,json={
        'password_actual':'Prueba-local-2026','password_nueva':'corta'})
    assert invalida.status_code==422 and 'corta' not in invalida.text
    assert c.post(ruta,headers=h,json={
        'password_actual':'Prueba-local-2026','password_nueva':'Nueva-clave-12345'}).status_code==204
    assert c.get('/api/puntos-calor',headers=h).status_code==401
    assert c.post('/api/auth/login',json={
        'usuario':'admin','password':'Prueba-local-2026'}).status_code==401
    nueva=c.post('/api/auth/login',json={
        'usuario':'admin','password':'Nueva-clave-12345'}).json()['access_token']
    auditoria=c.get('/api/admin/auditoria',headers={'Authorization':'Bearer '+nueva}).json()
    assert any(a['accion']=='usuario.cambiar_clave' and a['objetivo']=='admin' for a in auditoria)

def test_correlacion_fuera_de_orden(sistema_pg):
    s=sistema_pg
    p=Observacion.normalizar(FixtureSatelitalAdapter().obtener(1)[0],'FIXTURE_DEMO','VIIRS_DEMO').datos()
    e=EstrategiaExperimental().evaluar(p,False); s.repo.guardar_evento(Evento.crear(EVALUADO,p['id'],e))
    assert not s.repo.obtener(EVALUADO,e['id'])['punto_registrado']
    s.repo.guardar_evento(Evento.crear(DETECTADO,p['id'],p))
    assert s.repo.obtener(EVALUADO,e['id'])['punto_registrado']

def test_nasa_no_evaluado():
    p=Observacion.normalizar(FixtureSatelitalAdapter().obtener(1)[0],'NASA_FIRMS','VIIRS_NOAA20_NRT').datos()
    r=EstrategiaExperimental().evaluar(p,True)
    assert r['estado']=='NO_EVALUADO' and not r['solicitar_alerta']

def test_reintentos_y_fallidos(sistema_pg):
    s=sistema_pg
    p=Observacion.normalizar(FixtureSatelitalAdapter().obtener(1)[0],'FIXTURE_DEMO','VIIRS_DEMO').datos()
    s.broker.publicar(Evento.crear(DETECTADO,p['id'],p))
    def fallo(e): raise RuntimeError('prueba')
    while s.broker.procesar_uno({'persistencia':fallo,'procesamiento':lambda e:None}): pass
    assert s.broker.resumen()=={'FALLIDO':1,'PROCESADO':1}

def test_swagger(entorno):
    c,s,h=entorno
    assert c.get('/docs').status_code==200
    schema=c.get('/openapi.json').json(); assert '/api/ingesta' in schema['paths'] and '/api/puntos-calor' in schema['paths']

def test_evento_payload_incompleto():
    p=Observacion.normalizar(FixtureSatelitalAdapter().obtener(1)[0],'FIXTURE_DEMO','VIIRS_DEMO').datos()
    del p['fecha']
    with pytest.raises(ValueError): Evento.desde_dict(asdict(Evento.crear(DETECTADO,p['id'],p)))

def test_consulta_evaluaciones_lote(entorno):
    c,s,h=entorno; cargar(c,s,h)
    p=c.get('/api/puntos-calor',headers=h).json()
    r=c.get('/api/evaluaciones',headers=h,params=[('punto_ids',p[0]['id']),('punto_ids',p[1]['id'])])
    assert r.status_code==200 and {e['punto_id'] for e in r.json()}=={p[0]['id'],p[1]['id']}


def test_geometria_y_filtro_espacial(entorno):
    c,s,h=entorno; cargar(c,s,h,False)
    p=c.get('/api/puntos-calor',headers=h).json()[0]
    with s.repo.conexion() as db:
        r=db.execute('SELECT ST_SRID(geom) AS srid, ST_X(geom) AS x, ST_Y(geom) AS y FROM registros WHERE tipo=%s AND id=%s',(DETECTADO,p['id'])).fetchone()
        assert r == {'srid':4326,'x':p['longitud'],'y':p['latitud']}
        assert db.execute("SELECT 1 FROM pg_indexes WHERE schemaname=%s AND indexname='idx_registros_geom'",(s.repo.schema,)).fetchone()
    r=c.get('/api/puntos-calor',headers=h,params={'sur':p['latitud']-.001,'norte':p['latitud']+.001,'oeste':p['longitud']-.001,'este':p['longitud']+.001})
    assert r.status_code==200 and p['id'] in {x['id'] for x in r.json()}
    assert c.get('/api/health').json()['almacenamiento']=='postgresql-postgis'


def test_usuario_duplicado(entorno):
    c,s,h=entorno
    payload={'usuario':'analista','password':'Prueba-local-123','rol':'analista'}
    assert c.post('/api/admin/usuarios',headers=h,json=payload).status_code==201
    assert c.post('/api/admin/usuarios',headers=h,json=payload).status_code==409
