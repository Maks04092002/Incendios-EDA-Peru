import os, secrets
from dataclasses import dataclass
from .postgres_repo import PostgresRepository
from .broker import BrokerLocal, RabbitMQPublisher
from .seguridad import JWTService, hash_password
from app.adaptadores.fuentes import FixtureSatelitalAdapter,NASAFirmsAdapter
from app.adaptadores.notificacion import NotificadorSimulado
from app.aplicacion.casos_uso import IngestaSatelitalUseCase, RegistrarEventoUseCase, EvaluadorRiesgoService, GestionarAlertasUseCase, ConsultarPuntosCalorUseCase
from app.dominio.estrategias import EstrategiaExperimental

@dataclass
class Sistema:
    repo: PostgresRepository
    broker: object
    jwt: JWTService
    handlers: dict
    consulta: ConsultarPuntosCalorUseCase
    modo: str
    cache_habilitada: bool = False
    def ingesta(self, fuente):
        adapter=FixtureSatelitalAdapter() if fuente=='demo' else NASAFirmsAdapter(os.getenv('NASA_FIRMS_MAP_KEY'))
        return IngestaSatelitalUseCase(adapter,self.broker)

def construir(database_url=None, admin_password=None, jwt_secret=None, modo=None, schema=None):
    repo=PostgresRepository(database_url or os.getenv('DATABASE_URL'), schema or os.getenv('DB_SCHEMA','incendios'), migrar=os.getenv('DB_AUTO_MIGRATE','1')=='1')
    password=admin_password or os.getenv('ADMIN_PASSWORD')
    if not repo.usuario('admin'):
        if not password or len(password)<12 or len(password)>128: raise RuntimeError('Configura ADMIN_PASSWORD (12 a 128 caracteres) antes de iniciar')
        repo.crear_usuario('admin',hash_password(password),'admin',inicial=True)
    secret=jwt_secret or os.getenv('JWT_SECRET') or secrets.token_urlsafe(48)
    if len(secret)<32: raise RuntimeError('JWT_SECRET debe tener al menos 32 caracteres')
    modo=modo or os.getenv('BROKER_MODE','local')
    if modo=='local': broker=BrokerLocal(repo)
    elif modo=='rabbitmq':
        url=os.getenv('RABBITMQ_URL')
        if not url: raise RuntimeError('RABBITMQ_URL no configurada')
        broker=RabbitMQPublisher(url)
    else: raise RuntimeError('BROKER_MODE no reconocido')
    handlers={'persistencia':RegistrarEventoUseCase(repo).ejecutar,'procesamiento':EvaluadorRiesgoService(EstrategiaExperimental(),broker,repo).ejecutar,'alertas':GestionarAlertasUseCase(NotificadorSimulado(repo)).ejecutar}
    lectura = repo
    redis_url = os.getenv('REDIS_URL')
    if redis_url:
        import hashlib
        from redis import Redis
        from .cache_redis import ConsultaConCache
        # Aislar bases/esquemas distintos; no exponer el DSN en claves.
        namespace = hashlib.sha256((repo.dsn + '|' + repo.schema).encode()).hexdigest()[:24]
        cliente = Redis.from_url(redis_url, socket_connect_timeout=0.3, socket_timeout=0.3, retry_on_timeout=False)
        lectura = ConsultaConCache(repo, cliente, namespace, int(os.getenv('CACHE_TTL_SECONDS','15')))
    return Sistema(repo,broker,JWTService(secret),handlers,ConsultarPuntosCalorUseCase(lectura),modo,cache_habilitada=bool(redis_url))
