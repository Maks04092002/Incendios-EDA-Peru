"""Adaptador HTTP: validación de contratos y delegación a casos de uso."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal
import csv, io, os
from app.aplicacion.puertos import UsuarioExistente
import jwt
from fastapi import FastAPI, Depends, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, ConfigDict, StrictBool
from app.dominio.modelos import DETECTADO,EVALUADO,ALERTA
from app.infraestructura.composicion import construir
from app.infraestructura.broker import WorkerLocal
from app.infraestructura.seguridad import verificar_password,hash_password
from app.infraestructura.vigilancia import Vigilancia

class Entrada(BaseModel):
    model_config=ConfigDict(extra='forbid')
class Credenciales(Entrada):
    usuario: str=Field(min_length=1,max_length=64)
    password: str=Field(min_length=1,max_length=128)
class NuevoUsuario(Credenciales):
    usuario: str=Field(pattern=r'^[a-zA-Z0-9_.-]{3,64}$')
    password: str=Field(min_length=12,max_length=128)
    rol: Literal['admin','analista']='analista'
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

def sistema(request:Request): return request.app.state.sistema

def actual(cred:Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)], s=Depends(sistema)):
    unauthorized=HTTPException(401,'Credenciales o token inválidos',headers={'WWW-Authenticate':'Bearer'})
    if not cred: raise unauthorized
    try: usuario=s.jwt.validar(cred.credentials)
    except jwt.InvalidTokenError: raise unauthorized
    row=s.repo.usuario(usuario)
    if not row or not row['activo']: raise unauthorized
    return {'usuario':row['usuario'],'rol':row['rol']}

def admin(u=Depends(actual)):
    if u['rol']!='admin': raise HTTPException(403,'Se requiere rol administrador')
    return u

def filtros(desde:datetime|None=None,hasta:datetime|None=None,fuente:Annotated[str|None,Query(max_length=64)]=None,sur:Annotated[float|None,Query(ge=-90,le=90)]=None,norte:Annotated[float|None,Query(ge=-90,le=90)]=None,oeste:Annotated[float|None,Query(ge=-180,le=180)]=None,este:Annotated[float|None,Query(ge=-180,le=180)]=None):
    def utc(dt):
        if dt is None: return None
        if dt.tzinfo is None: raise HTTPException(422,'La fecha debe incluir zona horaria (ej. Z)')
        return dt.astimezone(timezone.utc).isoformat()
    d,h=utc(desde),utc(hasta)
    if (d and h and d>h) or (sur is not None and norte is not None and sur>norte) or (oeste is not None and este is not None and oeste>este): raise HTTPException(422,'Intervalo invertido')
    return {'desde':d,'hasta':h,'fuente':fuente,'sur':sur,'norte':norte,'oeste':oeste,'este':este}


def crear_app(sistema_prueba=None):
    @asynccontextmanager
    async def lifespan(app):
        s=sistema_prueba or construir(); app.state.sistema=s
        worker=WorkerLocal(s.broker,s.handlers) if s.modo=='local' else None
        vigilancia=Vigilancia(s, habilitada=False if sistema_prueba is not None else None)
        app.state.vigilancia=vigilancia
        if worker: worker.iniciar()
        vigilancia.iniciar()
        try: yield
        finally:
            vigilancia.cerrar()
            if worker: worker.cerrar()
    app=FastAPI(title='Incendios EDA Perú',version='0.2.0',description='Vigilancia de focos satelitales y peligro meteorológico en el Perú. Un punto de calor requiere verificación. Una ingesta aceptada indica publicación en el broker.',lifespan=lifespan)
    app.add_middleware(CORSMiddleware,allow_origins=[o.strip() for o in os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if o.strip()],allow_methods=['GET','POST','PATCH'],allow_headers=['Authorization','Content-Type'])

    @app.get('/api/health',tags=['M6 Administración'])
    def health(response: Response,s=Depends(sistema)):
        ok=s.repo.salud()
        if not ok: response.status_code=503
        return {'estado':'ok' if ok else 'error','broker_configurado':s.modo,'cache_configurada':s.cache_habilitada,'cache_ttl_seconds':int(os.getenv('CACHE_TTL_SECONDS','15')) if s.cache_habilitada else None,'almacenamiento':'postgresql-postgis','alcance':'salud de PostgreSQL y PostGIS; cache_configurada describe la configuración y no sustituye un PING de Redis'}

    @app.post('/api/auth/login',response_model=Token,tags=['M6 Administración'])
    def login(c:Credenciales,s=Depends(sistema)):
        row=s.repo.usuario(c.usuario)
        if not row or not row['activo'] or not verificar_password(c.password,row['hash']): raise HTTPException(401,'Credenciales inválidas',headers={'WWW-Authenticate':'Bearer'})
        return Token(access_token=s.jwt.emitir(row['usuario']),rol=row['rol'])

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
    def puntos(f=Depends(filtros),limite:Annotated[int,Query(ge=1,le=500)]=100,offset:Annotated[int,Query(ge=0)]=0,u=Depends(actual),s=Depends(sistema)):
        return s.consulta.ejecutar(f,limite,offset)

    @app.get('/api/puntos-calor/exportar',tags=['M4 Monitoreo'],response_class=Response)
    def exportar(f=Depends(filtros),u=Depends(actual),s=Depends(sistema)):
        filas=s.consulta.ejecutar(f,10001,0)
        if len(filas)>10000: raise HTTPException(422,'Acota los filtros: máximo 10000 filas por exportación')
        campos=['id','latitud','longitud','fecha','fuente','producto','confianza','brillo','frp']
        out=io.StringIO(); w=csv.DictWriter(out,fieldnames=campos,extrasaction='ignore'); w.writeheader()
        for fila in filas:
            # Protección de celdas textuales externas frente a fórmulas en Excel.
            fila=dict(fila)
            for k in ('fuente','producto','confianza'):
                v=fila.get(k)
                if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r')): fila[k]="'"+v
            w.writerow(fila)
        return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=puntos-calor.csv'})

    @app.get('/api/puntos-calor/{id}',response_model=Punto,tags=['M2/M4 Consulta'])
    def detalle(id:str,u=Depends(actual),s=Depends(sistema)):
        result=s.repo.obtener(DETECTADO,id)
        if result is None: raise HTTPException(404,'Punto de calor no encontrado')
        return result

    @app.get('/api/evaluaciones',response_model=list[Evaluacion],tags=['M3 Evaluación'])
    def evaluaciones(punto_id:str|None=None,punto_ids:Annotated[list[str]|None,Query(max_length=100)]=None,limite:Annotated[int,Query(ge=1,le=500)]=100,offset:Annotated[int,Query(ge=0)]=0,u=Depends(actual),s=Depends(sistema)):
        return s.repo.consultar(EVALUADO,{'punto_id':punto_id,'punto_ids':punto_ids},limite,offset)

    @app.get('/api/alertas',response_model=list[Alerta],tags=['M5 Alertas'])
    def alertas(punto_id:str|None=None,limite:Annotated[int,Query(ge=1,le=500)]=100,offset:Annotated[int,Query(ge=0)]=0,u=Depends(actual),s=Depends(sistema)):
        return s.repo.consultar(ALERTA,{'punto_id':punto_id},limite,offset)

    @app.get('/api/capas',tags=['M4 Monitoreo'])
    def capas(u=Depends(actual)): return {'disponible':False,'capas':[],'motivo':'Capas territoriales aún no integradas'}

    @app.get('/api/admin/usuarios',tags=['M6 Administración'])
    def usuarios(u=Depends(admin),s=Depends(sistema)): return s.repo.listar_usuarios()

    @app.post('/api/admin/usuarios',status_code=201,tags=['M6 Administración'])
    def crear_usuario(c:NuevoUsuario,u=Depends(admin),s=Depends(sistema)):
        try: s.repo.crear_usuario(c.usuario,hash_password(c.password),c.rol,u['usuario'])
        except UsuarioExistente: raise HTTPException(409,'Usuario ya existe')
        return {'usuario':c.usuario,'rol':c.rol}

    @app.patch('/api/admin/usuarios/{nombre}',tags=['M6 Administración'])
    def editar(nombre:str,c:EditarUsuario,u=Depends(admin),s=Depends(sistema)):
        try: ok=s.repo.editar_usuario(u['usuario'],nombre,c.rol,c.activo)
        except ValueError as exc: raise HTTPException(422,str(exc))
        if not ok: raise HTTPException(404,'Usuario no encontrado')
        return {'usuario':nombre,'rol':c.rol,'activo':c.activo}

    @app.get('/api/admin/configuracion',tags=['M6 Administración'])
    def config(u=Depends(admin),s=Depends(sistema)): return s.repo.configuracion()

    @app.patch('/api/admin/configuracion',tags=['M6 Administración'])
    def editar_config(c:Configuracion,u=Depends(admin),s=Depends(sistema)): return s.repo.actualizar_config(u['usuario'],c.alertas_demo)

    @app.get('/api/admin/auditoria',tags=['M6 Administración'])
    def auditoria(u=Depends(admin),s=Depends(sistema)): return s.repo.auditoria()

    return app
