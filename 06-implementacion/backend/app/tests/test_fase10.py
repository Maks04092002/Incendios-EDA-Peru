"""Regresiones de aceptación académica en recursos dedicados a RC4."""
from dataclasses import asdict
from datetime import date
from email import policy
from email.parser import BytesParser
import csv
import io
import json
import os
from pathlib import Path
from socketserver import StreamRequestHandler, TCPServer
from threading import Thread
from uuid import uuid4

import pika
import psycopg
import pytest

from app.adaptadores.correo import ConfigCorreo, TransporteSMTP
from app.adaptadores.fuentes import FixtureSatelitalAdapter
from app.aplicacion.casos_uso import GestionarAlertasUseCase, IngestaSatelitalUseCase
from app.dominio.estrategias import EstrategiaExperimental
from app.dominio.modelos import ALERTA, AVISO, DETECTADO, Evento, Observacion
from app.infraestructura.broker import RabbitMQPublisher
from app.infraestructura.cola_correo import ColaCorreo
from app.infraestructura.territorio import ContextoANPPostGIS, importar_anp
from app.tests.test_sistema import cargar, entorno, esperar, sistema_pg  # fixtures compartidos


def observacion(confianza='h', lon=-74, lat=-10):
    fila = FixtureSatelitalAdapter().obtener(1)[0]
    fila.update(longitude=lon, latitude=lat, confidence=confianza)
    punto = Observacion.normalizar(fila, 'FIXTURE_DEMO', 'VIIRS_DEMO')
    return Evento.crear(DETECTADO, punto.id, punto.datos())


def poligono(codigo, x0, y0, x1, y1):
    return {'type': 'Feature', 'properties': {'anp_codi': codigo, 'anp_nomb': 'Área sintética '+codigo,
             'anp_cate': 'Prueba'}, 'geometry': {'type': 'Polygon',
             'coordinates': [[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]]]}}


def versionar(tmp_path, sistema, geometrias, alcance='Cobertura sintética'):
    geo = tmp_path/'areas.json'
    meta = tmp_path/'meta.json'
    geo.write_text(json.dumps({'type': 'FeatureCollection', 'features': geometrias}), encoding='utf8')
    meta.write_text(json.dumps({'fuente':'Fixture sintético', 'url':'https://catalogo.example.test/anp',
                    'licencia':'Fixture local', 'alcance':alcance,
                    'fecha_corte':'2026-01-01', 'fecha_descarga':date.today().isoformat()}), encoding='utf8')
    return importar_anp(sistema.repo, geo, meta)


def test_ca_003_03_contexto_postgis_y_outbox_congelado(tmp_path, entorno):
    c, s, h = entorno
    assert c.get('/api/capas', headers=h).json()['disponible'] is False
    with s.repo.conexion() as db:
        assert ContextoANPPostGIS(db).consultar(-10,-74) == {'estado':'SIN_DATOS','areas':[]}

    areas = [poligono('A',-75,-11,-73,-9), poligono('B',-74,-10,-72,-8)]
    actual = versionar(tmp_path,s,areas)
    assert versionar(tmp_path,s,areas) == actual
    assert c.get('/api/capas',headers=h).json()['capas'][0]['version'] == actual['version']
    with s.repo.conexion() as db:
        capa = ContextoANPPostGIS(db)
        assert capa.consultar(-11.5,-75)['estado']=='SIN_COINCIDENCIA'
        assert [(x['codigo'],x['posicion']) for x in capa.consultar(-10.5,-74.5)['areas']]==[('A','INTERIOR')]
        assert [(x['codigo'],x['posicion']) for x in capa.consultar(-10,-74)['areas']]==[('A','INTERIOR'),('B','LIMITE')]
        assert [(x['codigo'],x['posicion']) for x in capa.consultar(-9.5,-73.5)['areas']]==[('A','INTERIOR'),('B','INTERIOR')]
    punto = observacion()
    eid = s.outbox.aceptar(punto)
    assert eid
    assert not esperar(s).get('FALLIDO')
    resultado = c.get('/api/evaluaciones', headers=h, params={'punto_id': punto.correlacion_id}).json()[0]
    assert resultado['contexto']['anp']['version']==actual['version']
    assert resultado['contexto']['anp']['fuente']=='Fixture sintético'
    assert resultado['contexto']['anp']['fecha_corte']=='2026-01-01'
    assert resultado['nivel']=='ALTO'
    nuevo = versionar(tmp_path,s,[poligono('C',-65,-9,-63,-7)])
    assert nuevo['version']!=actual['version']
    assert s.outbox.aceptar(punto)==eid
    with s.repo.conexion() as db:
        fila=db.execute('SELECT resultado FROM decisiones_eda WHERE evento_entrada=%s',(punto.id,)).fetchone()
        assert fila['resultado']['contexto']['anp']['version']==actual['version']


def test_importacion_rechaza_geometria_invalida_y_conserva_version(tmp_path, sistema_pg):
    ok = poligono('A',-75,-11,-73,-9)
    actual = versionar(tmp_path,sistema_pg,[ok])
    mala=poligono('B',-75,-11,-73,-9)
    mala['geometry']['coordinates']=[[[-75,-11],[-73,-9],[-75,-9],[-73,-11],[-75,-11]]]
    with pytest.raises(psycopg.errors.CheckViolation):
        versionar(tmp_path,sistema_pg,[ok,mala])
    with sistema_pg.repo.conexion() as db:
        assert ContextoANPPostGIS(db).metadatos()['version']==actual['version']
        assert db.execute('SELECT count(*) n FROM anp_version').fetchone()['n']==1


def test_ca_001_03_fecha_y_fuente_rechazadas_sin_publicar():
    fila = FixtureSatelitalAdapter().obtener(1)[0]
    delim = dict(fila)
    del delim['acq_date']
    class Fuente:
        fuente='FIXTURE_DEMO'
        producto='VIIRS_DEMO'
        def obtener(self, _dias): return [delim]
    class Bus:
        def publicar(self, _evento): pytest.fail('Ingesta inválida publicada')
    fuente=Fuente()
    assert IngestaSatelitalUseCase(fuente,Bus()).ejecutar()['rechazados']==1
    fuente.fuente=''
    delim.update(fila)
    assert IngestaSatelitalUseCase(fuente,Bus()).ejecutar()['rechazados']==1
    raw=asdict(observacion())
    del raw['datos']['fuente']
    with pytest.raises(ValueError,match='Payload incompleto'):
        Evento.desde_dict(raw)


@pytest.mark.parametrize(('confianza','nivel','solicita'),[('l','BAJO',False),('n','MEDIO',False),('h','ALTO',True),('',None,False)])
def test_ca_003_01_resultado_y_version_esperados(confianza,nivel,solicita):
    resultado=EstrategiaExperimental().evaluar(observacion(confianza).datos,True)
    assert (resultado['version_regla'],resultado['nivel'],resultado['solicitar_alerta'])==('demo-1',nivel,solicita)


def test_ca_004_04_csv_todos_los_campos(entorno):
    c,s,h=entorno
    cargar(c,s,h,False)
    params={'desde':'2026-11-21T00:00:00Z','hasta':'2026-11-21T23:59:59Z'}
    csv_datos=c.get('/api/puntos-calor/exportar',headers=h,params=params)
    assert csv_datos.status_code==200
    reader=csv.DictReader(io.StringIO(csv_datos.text.split('\n',1)[1]),delimiter=';')
    assert reader.fieldnames==['id','latitud','longitud','fecha_local','hora_local',
                               'fuente','producto','confianza','brillo','frp']
    puntos=c.get('/api/puntos-calor',headers=h,params=params).json()
    assert len(puntos)==2
    filas=list(reader)
    assert {fila['id'] for fila in filas}=={punto['id'] for punto in puntos}
    assert all(fila['fecha_local']=='2026-11-21' for fila in filas)
    assert all(len(fila['latitud'].split('.')[1])==5 and len(fila['longitud'].split('.')[1])==5
               for fila in filas)


def test_ca_006_06_config_invalida_sin_efectos(entorno):
    c,_,h=entorno
    ruta='/api/admin/configuracion'
    antes=c.get(ruta,headers=h).json()
    auditoria=c.get('/api/admin/auditoria',headers=h).json()
    assert c.patch(ruta,headers=h,json={'alertas_demo':'true'}).status_code==422
    assert c.get(ruta,headers=h).json()==antes
    assert c.get('/api/admin/auditoria',headers=h).json()==auditoria


class CapturaSMTP(StreamRequestHandler):
    def handle(self):
        self.wfile.write(b'220 captura.test SMTP\r\n')
        while linea:=self.rfile.readline():
            directiva=linea.split(None,1)[0].upper()
            if directiva in (b'EHLO',b'HELO',b'MAIL',b'RCPT'):
                self.wfile.write(b'250 OK\r\n')
            elif directiva==b'DATA':
                self.wfile.write(b'354 Contin\r\n')
                bloques=[]
                while True:
                    linea=self.rfile.readline()
                    if not linea or linea==b'.\r\n': break
                    bloques.append(linea)
                self.server.recibidos.append(b''.join(bloques))
                if self.server.responder_data is None:
                    return
                self.wfile.write(self.server.responder_data)
            else:
                self.wfile.write(b'500 Invalido\r\n')


@pytest.fixture
def captura():
    with TCPServer(('127.0.0.1',0),CapturaSMTP) as smtp:
        smtp.recibidos=[]
        smtp.responder_data=b'250 Aceptado\r\n'
        hilo=Thread(target=smtp.serve_forever,daemon=True)
        hilo.start()
        try:
            destino='expositor@institucion.test'
            yield smtp, ConfigCorreo('127.0.0.1',smtp.server_address[1],'captura_local','rc4@producto.test',(destino,)), destino
        finally:
            smtp.shutdown()
            hilo.join(timeout=5)


def alerta(s):
    solicitud = observacion()
    return s.outbox.evaluador.eventos(solicitud,True)[1]


def test_ca_005_04_correo_e2e_local_y_deduplicacion(sistema_pg,captura):
    s=sistema_pg
    smtp,config,destino=captura
    salida=alerta(s)
    cola=ColaCorreo(s.repo,config.destinos)
    gestionar=GestionarAlertasUseCase(s.handlers['alertas'].__self__.notificador,cola)
    gestionar.ejecutar(salida)
    gestionar.ejecutar(salida)
    assert cola.resumen()=={'PENDIENTE':1}
    transporte=TransporteSMTP(config)
    assert transporte.enviar(salida.datos,'ajeno@institucion.test','id').codigo=='DESTINO_NO_AUTORIZADO'
    assert cola.procesar_uno(transporte)
    assert not cola.procesar_uno(transporte)
    assert cola.resumen()=={'ACEPTADO_PROVEEDOR':1}
    assert len(smtp.recibidos)==1
    mensaje=BytesParser(policy=policy.default).parsebytes(smtp.recibidos[0])
    cuerpo=mensaje.get_content()
    assert mensaje['To'].addresses[0].addr_spec==destino
    campos=salida.datos
    assert f"Coordenadas (latitud, longitud): {campos['latitud']}, {campos['longitud']}" in cuerpo
    assert f"Fecha (UTC): {campos['fecha']}" in cuerpo
    assert f"Nivel experimental: {campos['nivel']}" in cuerpo
    assert all(campos[k] in cuerpo for k in ('punto_id','id','evaluacion_id'))
    assert AVISO in cuerpo


def test_ca_005_03_indisponibilidad_reintentos_y_sin_entrega_falsa(sistema_pg,captura):
    smtp,config,_=captura
    cola=ColaCorreo(sistema_pg.repo,config.destinos)
    cola.notificar(alerta(sistema_pg).datos)
    smtp.responder_data=b'451 Temporal\r\n'
    for estado in ('REINTENTAR','REINTENTAR','FALLIDO'):
        assert cola.procesar_uno(TransporteSMTP(config))
        assert cola.resumen()=={estado:1}
        with sistema_pg.repo.conexion() as db:
            db.execute("UPDATE notificacion_correo SET siguiente=clock_timestamp() WHERE estado='REINTENTAR'")
    assert not cola.procesar_uno(TransporteSMTP(config))
    assert len(smtp.recibidos)==3


def test_smtp_data_sin_respuesta_es_incierto_y_no_reenvia(sistema_pg,captura):
    smtp,config,_=captura
    cola=ColaCorreo(sistema_pg.repo,config.destinos)
    cola.notificar(alerta(sistema_pg).datos)
    smtp.responder_data=None
    assert cola.procesar_uno(TransporteSMTP(config))
    assert cola.resumen()=={'INCIERTO':1}
    assert not cola.procesar_uno(TransporteSMTP(config))
    assert len(smtp.recibidos)==1


def test_lease_expirado_no_repite_correo(sistema_pg,captura):
    _,config,_=captura
    cola=ColaCorreo(sistema_pg.repo,config.destinos)
    cola.notificar(alerta(sistema_pg).datos)
    assert cola._reservar(uuid4())
    with sistema_pg.repo.conexion() as db:
        db.execute("UPDATE notificacion_correo SET lease_hasta=clock_timestamp()-interval '1 second'")
    assert not cola.procesar_uno(TransporteSMTP(config))
    assert cola.resumen()=={'INCIERTO':1}


def amqp_laboratorio():
    from urllib.parse import urlsplit
    url=os.getenv('TEST_RABBITMQ_URL')
    if not url:
        pytest.skip('Se requiere RabbitMQ dedicado a las pruebas')
    parsed=urlsplit(url)
    assert parsed.hostname=='127.0.0.1' and parsed.path.startswith('/ci_')
    return url


def test_ca_001_04_corte_publicacion_amqp_y_recuperacion(monkeypatch):
    url=amqp_laboratorio()
    publicador=RabbitMQPublisher(url)
    original=pika.adapters.blocking_connection.BlockingChannel.confirm_delivery
    def cerrar_al_confirmar(canal, *args, **kwargs):
        original(canal,*args,**kwargs)
        canal.connection.close()
    with monkeypatch.context() as contexto:
        contexto.setattr(pika.adapters.blocking_connection.BlockingChannel,'confirm_delivery',cerrar_al_confirmar)
        resultado=IngestaSatelitalUseCase(FixtureSatelitalAdapter(),publicador).ejecutar()
    assert [resultado[k] for k in ('publicados','rechazados','fallos_publicacion')]==[0,1,4]
    assert IngestaSatelitalUseCase(FixtureSatelitalAdapter(),publicador).ejecutar()['publicados']==4
    with pika.BlockingConnection(pika.URLParameters(url)) as conexion:
        canal=conexion.channel()
        for rol in ('persistencia','procesamiento','alertas'):
            canal.queue_purge(f'incendios.{rol}')


def test_ca_002_04_perdida_postgis_antes_commit_y_reentrega_amqp(sistema_pg):
    url=amqp_laboratorio()
    s=sistema_pg
    evento=observacion()
    cola='rc4_interrupcion_'+uuid4().hex
    with pika.BlockingConnection(pika.URLParameters(url)) as conexion:
        canal=conexion.channel()
        canal.queue_declare(queue=cola,exclusive=True)
        canal.confirm_delivery()
        canal.basic_publish('',cola,json.dumps(asdict(evento)).encode(),mandatory=True)
        delivery,_,msg=canal.basic_get(cola,auto_ack=False)
        assert delivery and not delivery.redelivered
        recibido=Evento.desde_dict(json.loads(msg))
        with pytest.raises(psycopg.OperationalError):
            with s.repo.transaccion_entrega() as db:
                s.repo.guardar_evento(recibido)
                pid=db.execute('SELECT pg_backend_pid() AS pid').fetchone()['pid']
                with psycopg.connect(s.repo.dsn,autocommit=True) as supervisor:
                    assert supervisor.execute('SELECT pg_terminate_backend(%s)',(pid,)).fetchone()[0]
                db.execute('SELECT 1')
        assert s.repo.obtener(DETECTADO,evento.correlacion_id) is None
        canal.basic_nack(delivery.delivery_tag,requeue=True)
        entrega,_,msg=canal.basic_get(cola,auto_ack=False)
        assert entrega and entrega.redelivered
        s.repo.guardar_evento(Evento.desde_dict(json.loads(msg)))
        canal.basic_ack(entrega.delivery_tag)
        s.repo.guardar_evento(recibido)
        with s.repo.conexion() as db:
            assert db.execute('SELECT count(*) AS n FROM registros WHERE id=%s',(evento.correlacion_id,)).fetchone()['n']==1


def test_starttls_conserva_host_para_verificar_certificado(monkeypatch):
    from app.adaptadores import correo

    class Smtp:
        def __init__(self, host, puerto, timeout):
            assert (host, puerto, timeout)==('smtp.example.test',587,5)
        def ehlo_or_helo_if_needed(self):
            return None
        def starttls(self, context):
            assert context.check_hostname
        def ehlo(self):
            return None
        def login(self, usuario, password):
            return None
        def mail(self, origen):
            return 250, b'OK'
        def rcpt(self, destino):
            return 250, b'OK'
        def data(self, payload):
            assert b'Subject:' in payload
            return 250, b'OK'
        def close(self):
            return None

    monkeypatch.setattr(correo.smtplib,'SMTP',Smtp)
    destino='expositor@institucion.test'
    config=ConfigCorreo('smtp.example.test',587,'starttls_prueba','prueba@producto.test',(destino,))
    evento=observacion()
    datos={'id':'alerta-prueba','punto_id':evento.correlacion_id,'evaluacion_id':'decision-prueba',
           'fecha':evento.datos['fecha'],'latitud':evento.datos['latitud'],'longitud':evento.datos['longitud'],'nivel':'ALTO'}
    assert TransporteSMTP(config).enviar(datos,destino,'unico').estado=='ACEPTADO_PROVEEDOR'
