import logging
from contextlib import nullcontext
from app.dominio.modelos import Evento, Observacion, DETECTADO, EVALUADO, ALERTA, identidad, AVISO, AVISO_TERMICO
from app.dominio.estrategias import IEstrategiaEvaluacionRiesgo
from .puertos import FilaRechazada, IFuenteSatelital, IEventPublisher, IPuntoCalorRepository, INotificador, IConfiguracion, IPuntoCalorConsulta, IContextoTerritorial

log = logging.getLogger(__name__)

class IngestaSatelitalUseCase:
    def __init__(self, fuente: IFuenteSatelital, publisher: IEventPublisher):
        self.fuente, self.publisher = fuente, publisher
    def ejecutar(self, dias=1):
        reporte = {'fuente': self.fuente.fuente, 'publicados': 0, 'rechazados': 0, 'fallos_publicacion': 0, 'errores': []}
        filas = self.fuente.obtener(dias)
        sesion = getattr(self.publisher, 'sesion_publicacion', None)
        with (sesion() if sesion else nullcontext(self.publisher.publicar)) as enviar:
            self._publicar(filas, enviar, reporte)
        return reporte

    def _publicar(self, filas, enviar, reporte):
        for n, fila in enumerate(filas, 1):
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
                    enviar(e)
                    reporte['publicados'] += 1
                    break
                except Exception:
                    log.warning('Publicación fallida: correlacion=%s intento=%s', punto.id, intento + 1)
            else:
                reporte['fallos_publicacion'] += 1

class RegistrarEventoUseCase:
    def __init__(self, repository: IPuntoCalorRepository): self.repository = repository
    def ejecutar(self, evento: Evento): self.repository.guardar_evento(evento)

class EvaluadorRiesgoService:
    def __init__(self, estrategia: IEstrategiaEvaluacionRiesgo, publisher: IEventPublisher, config: IConfiguracion):
        self.estrategia, self.publisher, self.config = estrategia, publisher, config
    def ejecutar(self, evento):
        alertas_demo = evento.datos['fuente'] not in ('SERFOR', 'NASA_FIRMS') and self.config.configuracion()['alertas_demo']
        for derivado in self.eventos(evento, alertas_demo):
            self.publisher.publicar(derivado)

    def eventos(self, evento, alertas_demo, revision='automatica', territorio: IContextoTerritorial | None = None):
        punto = evento.datos
        fuente = punto['fuente']
        if fuente in ('SERFOR', 'NASA_FIRMS'):
            resultado, alerta = self._revision_operativa(punto, fuente)
        else:
            resultado = self.estrategia.evaluar(punto, alertas_demo)
            alerta = None
            if resultado['solicitar_alerta']:
                alerta = {
                    'punto_id': punto['id'], 'nivel': resultado['nivel'], 'fecha': punto['fecha'],
                    'latitud': punto['latitud'], 'longitud': punto['longitud'],
                    'advertencia': AVISO, 'estado': 'PENDIENTE', 'canal': 'SIMULADO',
                }
        if territorio is not None:
            anp = territorio.consultar(punto['latitud'], punto['longitud'])
            contexto = {**resultado['contexto'], 'anp': anp, 'disponible': anp['estado'] != 'SIN_DATOS'}
            contexto.pop('motivo', None)
            resultado = {**resultado, 'contexto': contexto}
        if revision != 'automatica':
            resultado = {**resultado, 'id': identidad(resultado['id'], 'reevaluacion', revision)}
        derivados = [Evento.crear(EVALUADO, evento.correlacion_id, resultado)]
        if alerta:
            canal_id = 'PANEL' if alerta['canal'] == 'PANEL' else 'canal_demo'
            alerta.update(id=identidad(resultado['id'], canal_id), evaluacion_id=resultado['id'])
            derivados.append(Evento.crear(ALERTA, evento.correlacion_id, alerta))
        return derivados

    @staticmethod
    def _revision_operativa(punto, fuente):
        serfor = fuente == 'SERFOR'
        version = 'serfor-revision-1' if serfor else 'firms-revision-1'
        advertencia = AVISO_TERMICO if serfor else (
            'Foco de calor reportado por NASA FIRMS. Verifica la ubicación con la autoridad competente.'
        )
        solicitar = serfor or (punto.get('confianza') or '').lower() in ('n', 'h')
        ubicacion = {campo: punto[campo] for campo in ('fecha', 'latitud', 'longitud')}
        resultado = {
            **ubicacion, 'id': identidad(punto['id'], version), 'punto_id': punto['id'],
            'version_regla': version, 'estado': 'NO_EVALUADO', 'nivel': None,
            'solicitar_alerta': solicitar, 'contexto': {'fuente': fuente}, 'advertencia': advertencia,
        }
        alerta = {
            **ubicacion, 'punto_id': punto['id'], 'nivel': 'REVISAR', 'estado': 'PUBLICADA',
            'canal': 'PANEL', 'advertencia': advertencia, 'fuente': fuente,
        } if solicitar else None
        return resultado, alerta


class GestionarAlertasUseCase:
    def __init__(self, notificador: INotificador, correo: INotificador | None = None):
        self.notificador = notificador
        self.correo = correo
    def ejecutar(self, evento):
        if evento.datos['canal'] == 'SIMULADO':
            self.notificador.notificar(evento.datos)
            if self.correo is not None:
                self.correo.notificar(evento.datos)

class ConsultarPuntosCalorUseCase:
    def __init__(self, lectura: IPuntoCalorConsulta): self.lectura = lectura
    def ejecutar(self, filtros, limite=100, offset=0): return self.lectura.consultar(DETECTADO, filtros, limite, offset)
