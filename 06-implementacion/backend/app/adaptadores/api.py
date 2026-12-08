"""Adaptador HTTP: validación de contratos y delegación a casos de uso."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal
from urllib.parse import urlsplit
import os
from psycopg import OperationalError
from psycopg_pool import PoolTimeout, TooManyRequests
from app.aplicacion.puertos import UsuarioExistente
from app.adaptadores.exportacion_csv import generar_csv
import jwt
from fastapi import FastAPI, Depends, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, ConfigDict, StrictBool
from app.dominio.modelos import DETECTADO,EVALUADO,ALERTA
from app.infraestructura.composicion import construir
from app.infraestructura.broker import WorkerLocal
from app.infraestructura.outbox import RelayOutbox
from app.infraestructura.territorio import ContextoANPPostGIS
from app.infraestructura.seguridad import HASH_FICTICIO, verificar_password,hash_password
from app.infraestructura.vigilancia import Vigilancia

class Entrada(BaseModel):
    model_config=ConfigDict(extra='forbid')
class Credenciales(Entrada):
    usuario: str=Field(min_length=1,max_length=64,pattern=r'^[^\x00]+$')
    password: str=Field(min_length=1,max_length=128)
class NuevoUsuario(Credenciales):
    usuario: str=Field(pattern=r'^[a-zA-Z0-9_.-]{3,64}$')
    password: str=Field(min_length=12,max_length=128)
    rol: Literal['admin','analista']='analista'
class NuevaClave(Entrada):
    password: str=Field(min_length=12,max_length=128)
class CambioClave(Entrada):
    password_actual: str=Field(min_length=1,max_length=128)
    password_nueva: str=Field(min_length=12,max_length=128)
class EditarUsuario(Entrada):
    rol: Literal['admin','analista']
    activo: StrictBool
class Configuracion(Entrada):
    alertas_demo: StrictBool
class Ingesta(Entrada):
    fuente: Literal['demo','nasa']='demo'
    dias: int=Field(default=1,ge=1,le=5)
class Token(BaseModel):
    access_token: str
    token_type: str='bearer'
    rol: str
class Reporte(BaseModel):
    fuente: str
    publicados: int
    rechazados: int
    fallos_publicacion: int
    errores: list[dict]
class Punto(BaseModel):
    id: str; latitud: float; longitud: float; fecha: str; fuente: str; producto: str
    confianza: str | None; brillo: float | None; frp: float | None; original: dict
class Evaluacion(BaseModel):
    id: str; punto_id: str; version_regla: str; estado: str; nivel: str | None
    solicitar_alerta: bool; contexto: dict; advertencia: str; latitud: float; longitud: float; fecha: str; punto_registrado: bool
class Alerta(BaseModel):
    id: str; punto_id: str; evaluacion_id: str; nivel: str; fecha: str; latitud: float; longitud: float
    advertencia: str; estado: str; canal: str; punto_registrado: bool
    mensaje: str | None=None; fecha_notificacion: str | None=None
    fuente: str | None = None

class EstadoFuente(BaseModel):
    estado: Literal['pendiente', 'actualizando', 'disponible', 'error', 'deshabilitada', 'sin_configurar']
    ultima_consulta: datetime | None
    ultima_actualizacion: datetime | None
    proxima_consulta: datetime | None

class ZonaPeligro(BaseModel):
    id: str
    nombre: str
    latitud: float
    longitud: float
    nivel: Literal['alto', 'muy_alto', 'extremo']
    rango: str
    valor: float | None
    geometria: dict

class PeligroMeteorologico(BaseModel):
    fuente: str
    fecha: datetime
    valido_hasta: datetime
    limite_por_nivel: int
    zonas: list[ZonaPeligro]

class ResumenVigilancia(BaseModel):
    fuentes: dict[str, EstadoFuente]
    peligro: PeligroMeteorologico | None

bearer=HTTPBearer(auto_error=False)
IdConsulta = Annotated[str, Field(min_length=1, max_length=256, pattern=r'^[^\x00]+$')]
LimitePagina = Annotated[int, Query(ge=1, le=500)]
OffsetPagina = Annotated[int, Query(ge=0, le=9_223_372_036_854_775_807)]

def sistema(request:Request): return request.app.state.sistema

def actual(cred:Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)], s=Depends(sistema)):
    unauthorized=HTTPException(401,'Credenciales o token inválidos',headers={'WWW-Authenticate':'Bearer'})
    if not cred: raise unauthorized
    try: claims=s.jwt.claims(cred.credentials)
    except jwt.InvalidTokenError: raise unauthorized
    row=s.repo.sesion_usuario(claims['sub'])
    if not row or not row['activo'] or row['token_version'] != claims.get('sv',0): raise unauthorized
    return {'usuario':row['usuario'],'rol':row['rol']}

def admin(u=Depends(actual)):
    if u['rol']!='admin': raise HTTPException(403,'Se requiere rol administrador')
    return u

def filtros(desde:datetime|None=None,hasta:datetime|None=None,fuente:Annotated[str|None,Query(max_length=64, pattern=r'^[^\x00]*$')]=None,sur:Annotated[float|None,Query(ge=-90,le=90)]=None,norte:Annotated[float|None,Query(ge=-90,le=90)]=None,oeste:Annotated[float|None,Query(ge=-180,le=180)]=None,este:Annotated[float|None,Query(ge=-180,le=180)]=None):
    def utc(dt):
        if dt is None: return None
        if dt.tzinfo is None: raise HTTPException(422,'La fecha debe incluir zona horaria (ej. Z)')
        try:
            return dt.astimezone(timezone.utc).isoformat()
        except (ValueError, OverflowError):
            raise HTTPException(422, 'Fecha fuera del rango UTC admitido') from None
    d,h=utc(desde),utc(hasta)
    if (d and h and d>h) or (sur is not None and norte is not None and sur>norte) or (oeste is not None and este is not None and oeste>este): raise HTTPException(422,'Intervalo invertido')
    return {'desde':d,'hasta':h,'fuente':fuente,'sur':sur,'norte':norte,'oeste':oeste,'este':este}


def crear_app(sistema_prueba=None):
    @asynccontextmanager
    async def lifespan(app):
        s=sistema_prueba or construir(); app.state.sistema=s
        worker=WorkerLocal(s.broker,s.handlers) if s.modo=='local' else None
        vigilancia=Vigilancia(s, habilitada=False if sistema_prueba is not None else None,
                              ejecutar=os.getenv('VIGILANCIA_EN_API', '1') == '1')
        app.state.vigilancia=vigilancia
        relay=RelayOutbox(s.outbox) if s.modo=='rabbitmq' and os.getenv('EDA_RELAY_EN_API','1')=='1' else None
        app.state.worker_eda=worker
        app.state.relay_eda=relay
        try:
            if worker: worker.iniciar()
            if relay: relay.iniciar()
            vigilancia.iniciar()
            yield
        finally:
            vigilancia.cerrar()
            if relay and relay.thread.ident is not None: relay.cerrar()
            if worker and worker.thread.ident is not None: worker.cerrar()
            if sistema_prueba is None: s.cerrar()
    exponer_docs = os.getenv('APP_PROFILE', 'desarrollo') != 'operacional'
    app=FastAPI(title='Incendios EDA Perú',version='0.2.0',description='Vigilancia de focos satelitales y peligro meteorológico en el Perú. Un punto de calor requiere verificación. Una ingesta aceptada indica publicación en el broker.',lifespan=lifespan,
                openapi_url='/openapi.json' if exponer_docs else None)
    origenes_default = 'http://localhost:5173,http://127.0.0.1:5173' if exponer_docs else ''
    origenes = [o.strip() for o in os.getenv('CORS_ORIGINS', origenes_default).split(',') if o.strip()]
    if not exponer_docs:
        for origen in origenes:
            url = urlsplit(origen)
            if (url.scheme != 'https' or not url.hostname or url.username is not None
                    or url.path or url.query or url.fragment or '*' in url.netloc):
                raise RuntimeError('CORS_ORIGINS exige orígenes HTTPS explícitos en el perfil operacional')
    app.add_middleware(CORSMiddleware,allow_origins=origenes,
                       allow_methods=['GET','POST','PATCH'],allow_headers=['Authorization','Content-Type'])

    async def postgres_no_disponible(request: Request, exc: Exception):
        return Response('{"detail":"Almacenamiento temporalmente indisponible"}',
                        status_code=503, media_type='application/json')

    for error in (OperationalError, PoolTimeout, TooManyRequests):
        app.add_exception_handler(error, postgres_no_disponible)

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(request: Request, exc: RequestValidationError):
        errores = exc.errors()
        ruta = request.url.path.rstrip('/')
        if request.method == 'POST' and (ruta in ('/api/auth/login', '/api/auth/cambiar-clave',
                                                  '/api/admin/usuarios')
                                          or ruta.startswith('/api/admin/usuarios/')
                                          and ruta.endswith('/restablecer-clave')):
            # Un error de cuerpo inválido puede contener el objeto completo.
            errores = [{clave: error[clave] for clave in ('type', 'loc', 'msg')} for error in errores]
        return JSONResponse({'detail': jsonable_encoder(errores)}, status_code=422)

    @app.get('/api/live', tags=['M6 Administración'])
    def live():
        return {'estado': 'vivo'}

    @app.get('/api/ready', responses={503:{'description':'Dependencia crítica indisponible'}}, tags=['M6 Administración'])
    def ready(request: Request, response: Response, s=Depends(sistema)):
        worker = request.app.state.worker_eda
        relay = request.app.state.relay_eda
        # Incluso el relay embebido debe haber actualizado su heartbeat.
        relay_activo = True if s.modo == 'local' else None
        if relay and not relay.thread.is_alive():
            relay_activo = False
        estado = s.operacion.estado(worker is None or worker.thread.is_alive(), relay_activo)
        if not estado['listo']:
            response.status_code = 503
        return estado

    @app.get('/api/health', responses={503:{'description':'Dependencia crítica indisponible'}}, tags=['M6 Administración'])
    def health(request: Request, response: Response, s=Depends(sistema)):
        estado = ready(request, response, s)
        return {
            'estado': 'ok' if estado['listo'] else 'error',
            'estado_operativo': estado['estado'], 'broker_configurado': s.modo,
            'cache_configurada': s.cache_habilitada, 'almacenamiento': 'postgresql-postgis',
            'cache_ttl_seconds': int(os.getenv('CACHE_TTL_SECONDS', '15')) if s.cache_habilitada else None,
            'alcance': 'Preparación del servicio. Redis degradado permite lecturas por PostgreSQL.',
        }

    @app.get('/api/admin/metricas', tags=['M6 Administración'])
    def metricas(u=Depends(admin), s=Depends(sistema)):
        return s.operacion.metricas()

    @app.post('/api/auth/login',response_model=Token,responses={429:{'description':'Cuota de autenticación agotada'}},tags=['M6 Administración'])
    def login(c: Credenciales, request: Request, s=Depends(sistema)):
        try:
            espera = s.limite_login.intentar(request.client.host if request.client else '')
        except Exception:
            raise HTTPException(503, 'Autenticación temporalmente indisponible') from None
        if espera:
            raise HTTPException(429, 'Demasiados intentos en esta ventana', headers={'Retry-After': str(espera)})
        row = s.repo.usuario(c.usuario)
        valida = verificar_password(c.password, row['hash'] if row else HASH_FICTICIO)
        if not row or not row['activo'] or not valida:
            raise HTTPException(401, 'Credenciales inválidas', headers={'WWW-Authenticate': 'Bearer'})
        return Token(access_token=s.jwt.emitir(row['usuario'], row['token_version']), rol=row['rol'])

    @app.post('/api/auth/cambiar-clave', status_code=204, tags=['M6 Administración'])
    def cambiar_clave(c: CambioClave, u=Depends(actual), s=Depends(sistema)):
        row = s.repo.usuario(u['usuario'])
        if not row or not verificar_password(c.password_actual, row['hash']):
            raise HTTPException(401, 'Contraseña actual incorrecta')
        if c.password_actual == c.password_nueva:
            raise HTTPException(422, 'La contraseña nueva debe ser diferente')
        if not s.repo.cambiar_clave(u['usuario'], row['hash'], hash_password(c.password_nueva)):
            raise HTTPException(409, 'La contraseña cambió durante la operación. Intenta de nuevo')
        return Response(status_code=204)

    @app.get('/api/vigilancia',response_model=ResumenVigilancia,tags=['M4 Monitoreo'])
    def vigilancia(request: Request,u=Depends(actual)):
        return request.app.state.vigilancia.estado()

    @app.post('/api/ingesta',status_code=202,response_model=Reporte,responses={503:{'description':'Fuente o publicación no disponible'}},tags=['M1 Ingesta'])
    def ingesta(data:Ingesta,u=Depends(admin),s=Depends(sistema)):
        try: reporte=s.ingesta(data.fuente).ejecutar(data.dias)
        except RuntimeError as exc: raise HTTPException(503,str(exc))
        if reporte['fallos_publicacion']:
            return Response(content=Reporte(**reporte).model_dump_json(),status_code=503,media_type='application/json')
        return reporte

    @app.get('/api/ingesta/estado',tags=['M1 Ingesta'])
    def estado(u=Depends(admin),s=Depends(sistema)):
        return {'modo':s.modo,'entregas':s.broker.resumen() if s.modo=='local' else None,'detalle':'En RabbitMQ revisar colas y dead letters desde infraestructura'}

    @app.get('/api/puntos-calor',response_model=list[Punto],tags=['M2/M4 Consulta'])
    def puntos(f=Depends(filtros),limite:LimitePagina=100,offset:OffsetPagina=0,u=Depends(actual),s=Depends(sistema)):
        return s.consulta.ejecutar(f,limite,offset)

    @app.get('/api/puntos-calor/exportar', tags=['M4 Monitoreo'], response_class=Response,
             responses={200: {'content': {'text/csv': {'schema': {'type': 'string'}}}}})
    def exportar(f=Depends(filtros),u=Depends(actual),s=Depends(sistema)):
        filas=s.consulta.ejecutar(f,10001,0)
        if len(filas)>10000: raise HTTPException(422,'Acota los filtros: máximo 10000 filas por exportación')
        return Response(generar_csv(filas), media_type='text/csv; charset=utf-8',
                        headers={'Content-Disposition': 'attachment; filename=focos-calor-peru.csv'})

    @app.get('/api/puntos-calor/{id}',response_model=Punto,tags=['M2/M4 Consulta'])
    def detalle(id:IdConsulta,u=Depends(actual),s=Depends(sistema)):
        result=s.repo.obtener(DETECTADO,id)
        if result is None: raise HTTPException(404,'Punto de calor no encontrado')
        return result

    @app.get('/api/evaluaciones',response_model=list[Evaluacion],tags=['M3 Evaluación'])
    def evaluaciones(punto_id:IdConsulta|None=None,punto_ids:Annotated[list[IdConsulta]|None,Query(max_length=100)]=None,limite:LimitePagina=100,offset:OffsetPagina=0,u=Depends(actual),s=Depends(sistema)):
        return s.repo.consultar(EVALUADO,{'punto_id':punto_id,'punto_ids':punto_ids},limite,offset)

    @app.get('/api/alertas',response_model=list[Alerta],tags=['M5 Alertas'])
    def alertas(punto_id:IdConsulta|None=None,limite:LimitePagina=100,offset:OffsetPagina=0,u=Depends(actual),s=Depends(sistema)):
        return s.repo.consultar(ALERTA,{'punto_id':punto_id},limite,offset)

    @app.get('/api/capas',tags=['M4 Monitoreo'])
    def capas(u=Depends(actual), s=Depends(sistema)):
        with s.repo.conexion() as db:
            capa = ContextoANPPostGIS(db).metadatos()
        return {'disponible': bool(capa), 'capas': [{'id': 'anp', **capa}] if capa else [],
                'motivo': None if capa else 'No hay una instantánea ANP cargada'}

    @app.get('/api/admin/usuarios',tags=['M6 Administración'])
    def usuarios(u=Depends(admin),s=Depends(sistema)): return s.repo.listar_usuarios()

    @app.post('/api/admin/usuarios',status_code=201,tags=['M6 Administración'])
    def crear_usuario(c:NuevoUsuario,u=Depends(admin),s=Depends(sistema)):
        try: s.repo.crear_usuario(c.usuario,hash_password(c.password),c.rol,u['usuario'])
        except UsuarioExistente: raise HTTPException(409,'Usuario ya existe')
        return {'usuario':c.usuario,'rol':c.rol}

    @app.patch('/api/admin/usuarios/{nombre}',tags=['M6 Administración'])
    def editar(nombre:IdConsulta,c:EditarUsuario,u=Depends(admin),s=Depends(sistema)):
        try: ok=s.repo.editar_usuario(u['usuario'],nombre,c.rol,c.activo)
        except ValueError as exc: raise HTTPException(422,str(exc))
        if not ok: raise HTTPException(404,'Usuario no encontrado')
        return {'usuario':nombre,'rol':c.rol,'activo':c.activo}

    @app.post('/api/admin/usuarios/{nombre}/revocar-sesiones', status_code=204, tags=['M6 Administración'])
    def revocar_sesiones(nombre: IdConsulta, u=Depends(admin), s=Depends(sistema)):
        if not s.repo.revocar_sesiones(u['usuario'], nombre):
            raise HTTPException(404, 'Usuario no encontrado')
        return Response(status_code=204)

    @app.post('/api/admin/usuarios/{nombre}/restablecer-clave', status_code=204,
              tags=['M6 Administración'])
    def restablecer_clave(nombre: IdConsulta, c: NuevaClave, u=Depends(admin), s=Depends(sistema)):
        if not s.repo.restablecer_clave(u['usuario'], nombre, hash_password(c.password)):
            raise HTTPException(404, 'Usuario no encontrado')
        return Response(status_code=204)

    @app.get('/api/admin/configuracion',tags=['M6 Administración'])
    def config(u=Depends(admin),s=Depends(sistema)): return s.repo.configuracion()

    @app.patch('/api/admin/configuracion',tags=['M6 Administración'])
    def editar_config(c:Configuracion,u=Depends(admin),s=Depends(sistema)): return s.repo.actualizar_config(u['usuario'],c.alertas_demo)

    @app.get('/api/admin/auditoria',tags=['M6 Administración'])
    def auditoria(u=Depends(admin),s=Depends(sistema)): return s.repo.auditoria()

    return app
