import logging
from app.dominio.modelos import Evento, Observacion, DETECTADO, EVALUADO, ALERTA, identidad, AVISO, AVISO_TERMICO
from app.dominio.estrategias import IEstrategiaEvaluacionRiesgo
from .puertos import FilaRechazada, IFuenteSatelital, IEventPublisher, IPuntoCalorRepository, INotificador, IConfiguracion, IPuntoCalorConsulta

log = logging.getLogger(__name__)

class IngestaSatelitalUseCase:
    def __init__(self, fuente: IFuenteSatelital, publisher: IEventPublisher):
        self.fuente, self.publisher = fuente, publisher
    def ejecutar(self, dias=1):
        reporte = {'fuente': self.fuente.fuente, 'publicados': 0, 'rechazados': 0, 'fallos_publicacion': 0, 'errores': []}
        for n, fila in enumerate(self.fuente.obtener(dias), 1):
            try:
                if isinstance(fila, FilaRechazada):
                    raise ValueError(fila.motivo)
                punto = Observacion.normalizar(fila, self.fuente.fuente, self.fuente.producto)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                reporte['rechazados'] += 1
                if len(reporte['errores']) < 50: reporte['errores'].append({'fila': n, 'motivo': str(exc)})
                continue
            e = Evento.crear(DETECTADO, punto.id, punto.datos())
            for intento in range(2):
                try:
                    self.publisher.publicar(e)
                    reporte['publicados'] += 1
                    break
                except Exception:
                    log.warning('Publicación fallida: correlacion=%s intento=%s', punto.id, intento + 1)
            else:
                reporte['fallos_publicacion'] += 1
        return reporte

class RegistrarEventoUseCase:
    def __init__(self, repository: IPuntoCalorRepository): self.repository = repository
    def ejecutar(self, evento: Evento): self.repository.guardar_evento(evento)

class EvaluadorRiesgoService:
    def __init__(self, estrategia: IEstrategiaEvaluacionRiesgo, publisher: IEventPublisher, config: IConfiguracion):
        self.estrategia, self.publisher, self.config = estrategia, publisher, config
    def ejecutar(self, evento):
        if evento.datos['fuente'] == 'SERFOR':
            return self._registrar_revision(evento, 'serfor-revision-1', AVISO_TERMICO, True)
        if evento.datos['fuente'] == 'NASA_FIRMS':
            confianza = (evento.datos['confianza'] or '').lower()
            aviso = 'Foco de calor reportado por NASA FIRMS. Verifica la ubicación con la autoridad competente.'
            return self._registrar_revision(evento, 'firms-revision-1', aviso, confianza in ('n', 'h'))
        resultado = self.estrategia.evaluar(evento.datos, self.config.configuracion()['alertas_demo'])
        self.publisher.publicar(Evento.crear(EVALUADO, evento.correlacion_id, resultado))
        if resultado['solicitar_alerta']:
            alerta = {'id': identidad(resultado['id'], 'canal_demo'), 'punto_id': resultado['punto_id'], 'evaluacion_id': resultado['id'], 'nivel': resultado['nivel'], 'fecha': resultado['fecha'], 'latitud': resultado['latitud'], 'longitud': resultado['longitud'], 'advertencia': AVISO, 'estado': 'PENDIENTE', 'canal': 'SIMULADO'}
            self.publisher.publicar(Evento.crear(ALERTA, evento.correlacion_id, alerta))

    def _registrar_revision(self, evento, version, advertencia, solicitar):
        punto = evento.datos
        ubicacion = {campo: punto[campo] for campo in ('fecha', 'latitud', 'longitud')}
        resultado = {
            **ubicacion, 'id': identidad(punto['id'], version),
            'punto_id': punto['id'], 'version_regla': version,
            'estado': 'NO_EVALUADO', 'nivel': None, 'solicitar_alerta': solicitar,
            'contexto': {'fuente': punto['fuente']}, 'advertencia': advertencia,
        }
        self.publisher.publicar(Evento.crear(EVALUADO, evento.correlacion_id, resultado))
        if not solicitar:
            return
        alerta = {
            **ubicacion, 'id': identidad(resultado['id'], 'PANEL'),
            'punto_id': punto['id'], 'evaluacion_id': resultado['id'],
            'nivel': 'REVISAR', 'estado': 'PUBLICADA', 'canal': 'PANEL',
            'advertencia': advertencia, 'fuente': punto['fuente'],
        }
        self.publisher.publicar(Evento.crear(ALERTA, evento.correlacion_id, alerta))

class GestionarAlertasUseCase:
    def __init__(self, notificador: INotificador): self.notificador = notificador
    def ejecutar(self, evento):
        if evento.datos['canal'] == 'SIMULADO':
            self.notificador.notificar(evento.datos)

class ConsultarPuntosCalorUseCase:
    def __init__(self, lectura: IPuntoCalorConsulta): self.lectura = lectura
    def ejecutar(self, filtros, limite=100, offset=0): return self.lectura.consultar(DETECTADO, filtros, limite, offset)
