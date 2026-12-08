import os
from dataclasses import dataclass
from .postgres_repo import PostgresRepository
from .broker import BrokerLocal, RabbitMQPublisher
from .outbox import DecisionOutbox
from .operacion_eda import OperacionEDA, configurar_logs, observar_consumo
from .seguridad import JWTService, LimiteLogin, hash_password
from app.adaptadores.fuentes import FixtureSatelitalAdapter,NASAFirmsAdapter
from app.adaptadores.notificacion import NotificadorSimulado
from app.adaptadores.correo import ConfigCorreo
from .cola_correo import ColaCorreo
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
    outbox: DecisionOutbox | None = None
    operacion: OperacionEDA | None = None
    limite_login: LimiteLogin | None = None
    def ingesta(self, fuente):
        adapter=FixtureSatelitalAdapter() if fuente=='demo' else NASAFirmsAdapter(os.getenv('NASA_FIRMS_MAP_KEY'))
        return IngestaSatelitalUseCase(adapter,self.broker)

    def cerrar(self):
        try:
            if self.operacion and self.operacion.cache is not None:
                self.operacion.cache.close()
        finally:
            self.repo.cerrar()

def construir(database_url=None, admin_password=None, jwt_secret=None, modo=None, schema=None):
    configurar_logs()
    jwt=JWTService.desde_entorno(jwt_secret)
    auto = os.getenv('DB_AUTO_MIGRATE', '0' if jwt.operacional else '1') == '1'
    if jwt.operacional and auto:
        raise RuntimeError('El perfil operacional exige migración con una conexión separada')
    repo=PostgresRepository(database_url or os.getenv('DATABASE_URL'), schema or os.getenv('DB_SCHEMA','incendios'), migrar=auto)
    try:
        return _ensamblar(repo, jwt, admin_password, modo)
    except BaseException:
        repo.cerrar()
        raise


def _ensamblar(repo, jwt, admin_password, modo):
    password=admin_password or os.getenv('ADMIN_PASSWORD')
    if not repo.usuario('admin'):
        if jwt.operacional:
            raise RuntimeError('Ejecuta el bootstrap de la cuenta inicial antes de iniciar')
        if not password or len(password)<12 or len(password)>128: raise RuntimeError('Configura ADMIN_PASSWORD (12 a 128 caracteres) antes de iniciar')
        repo.crear_usuario('admin',hash_password(password),'admin',inicial=True)
    modo=modo or os.getenv('BROKER_MODE','local')
    if modo=='local': broker=BrokerLocal(repo)
    elif modo=='rabbitmq':
        url=os.getenv('RABBITMQ_URL')
        if not url: raise RuntimeError('RABBITMQ_URL no configurada')
        declarar = os.getenv('RABBITMQ_DECLARE_TOPOLOGY', '0' if jwt.operacional else '1') == '1'
        if jwt.operacional and declarar:
            raise RuntimeError('La topología AMQP se provisiona con una identidad separada')
        health_url = os.getenv('RABBITMQ_HEALTH_URL')
        if jwt.operacional and not health_url:
            raise RuntimeError('Configura la identidad AMQP de diagnóstico')
        broker=RabbitMQPublisher(url, declarar, os.getenv('RABBITMQ_CONSUMER_URL'), health_url)
    else: raise RuntimeError('BROKER_MODE no reconocido')
    outbox=DecisionOutbox(repo,EvaluadorRiesgoService(EstrategiaExperimental(),broker,repo),broker)
    correo = ConfigCorreo.desde_entorno()
    cola_correo = ColaCorreo(repo, correo.destinos) if correo else None
    handlers={'persistencia':RegistrarEventoUseCase(repo).ejecutar,'procesamiento':outbox.aceptar,'alertas':GestionarAlertasUseCase(NotificadorSimulado(repo), cola_correo).ejecutar}
    if modo == 'rabbitmq':
        handlers={rol: observar_consumo(repo, rol, handler) for rol, handler in handlers.items()}
    limite_login = LimiteLogin(repo)
    cliente = None
    lectura = repo
    redis_url = os.getenv('REDIS_URL')
    if redis_url:
        import hashlib
        from redis import Redis
        from .cache_redis import ConsultaConCache
        # Aislar bases/esquemas distintos; no exponer el DSN en claves.
        namespace = hashlib.sha256((repo.dsn + '|' + repo.schema).encode()).hexdigest()[:24]
        ttl = int(os.getenv('CACHE_TTL_SECONDS', '15'))
        cliente = Redis.from_url(redis_url, socket_connect_timeout=0.3, socket_timeout=0.3, retry_on_timeout=False)
        try:
            lectura = ConsultaConCache(repo, cliente, namespace, ttl)
        except BaseException:
            cliente.close()
            raise
    return Sistema(repo,broker,jwt,handlers,ConsultarPuntosCalorUseCase(lectura),modo,cache_habilitada=bool(redis_url),outbox=outbox,operacion=OperacionEDA(repo,broker,cliente),limite_login=limite_login)
