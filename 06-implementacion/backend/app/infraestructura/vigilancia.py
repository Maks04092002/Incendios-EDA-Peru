"""Consultas automáticas de fuentes públicas, compartidas por las réplicas."""
from datetime import datetime, timedelta, timezone
import logging
import os
import ssl
from threading import Event, Thread
from urllib.error import HTTPError, URLError

from app.adaptadores.fuentes import NASAFirmsAdapter
from app.adaptadores.serfor import SerforAdapter
from app.adaptadores.senamhi import BoletinNoVigente, SenamhiAdapter
from app.aplicacion.casos_uso import IngestaSatelitalUseCase


log = logging.getLogger(__name__)


def _categoria_error(exc):
    """Clasifica sin registrar URLs, credenciales ni respuestas del proveedor."""
    if isinstance(exc, HTTPError):
        return 'http'
    if isinstance(exc, URLError):
        exc = exc.reason
    if isinstance(exc, ssl.SSLCertVerificationError):
        return 'certificado_tls'
    if isinstance(exc, (TimeoutError, OSError)):
        return 'conexion'
    if isinstance(exc, ValueError):
        return 'datos_invalidos'
    return 'procesamiento'


class Vigilancia:
    def __init__(self, sistema, habilitada=None, reloj=None, ejecutar=True):
        self.repo = sistema.repo
        self.habilitada = (os.getenv('VIGILANCIA_AUTOMATICA', '1') == '1'
                           if habilitada is None else habilitada)
        self.reloj = reloj or (lambda: datetime.now(timezone.utc))
        self.detener = Event()
        ingesta = IngestaSatelitalUseCase(SerforAdapter(), sistema.broker)
        nasa = NASAFirmsAdapter(os.getenv('NASA_FIRMS_MAP_KEY'))
        ingesta_nasa = IngestaSatelitalUseCase(nasa, sistema.broker)
        peligro = SenamhiAdapter()
        self.fuentes = {
            'serfor': (timedelta(minutes=15), lambda: self._focos(ingesta)),
            'peligro': (timedelta(hours=1), peligro.obtener),
            'nasa': (timedelta(minutes=30), (lambda: self._focos(ingesta_nasa)) if nasa.clave else None),
        }
        self.hilos = [
            Thread(target=self._ciclo, args=(fuente,), name=f'vigilancia-{fuente}', daemon=True)
            for fuente, (_, consultar) in self.fuentes.items() if consultar is not None
        ] if self.habilitada and ejecutar else []

    def iniciar(self):
        for hilo in self.hilos:
            hilo.start()

    def esperar(self):
        for hilo in self.hilos:
            hilo.join()

    def cerrar(self):
        self.detener.set()
        for hilo in self.hilos:
            if hilo.ident is not None:
                hilo.join(timeout=2)

    def _ciclo(self, fuente):
        while not self.detener.is_set():
            try:
                self.consultar_si_corresponde(fuente)
            except Exception:
                log.error('No se pudo registrar el estado de vigilancia: %s', fuente)
            self.detener.wait(30)

    @staticmethod
    def _focos(ingesta):
        reporte = ingesta.ejecutar(2)
        if reporte['fallos_publicacion'] or (reporte['rechazados'] and not reporte['publicados']):
            raise RuntimeError('No se completó el procesamiento de los focos')
        return {'publicados': reporte['publicados']}

    def consultar_si_corresponde(self, fuente):
        intervalo, consultar = self.fuentes[fuente]
        if consultar is None:
            return
        with self.repo.bloqueo_vigilancia(fuente) as adquirido:
            if not adquirido or self.detener.is_set():
                return
            inicio = self.reloj()
            if not self.repo.iniciar_consulta_vigilancia(fuente, inicio, inicio + intervalo):
                return
            try:
                datos = consultar()
                if fuente == 'peligro' and datetime.fromisoformat(datos['valido_hasta']) <= self.reloj():
                    raise BoletinNoVigente('El boletín preventivo ha perdido vigencia')
            except BoletinNoVigente:
                log.info('SENAMHI aún no tiene un boletín vigente para Perú')
                estado, demora, datos = 'pendiente', intervalo, None
            except Exception as exc:
                log.warning('La consulta de vigilancia no se completó: %s categoria=%s',
                            fuente, _categoria_error(exc))
                estado, demora, datos = 'error', timedelta(minutes=5), None
            else:
                estado, demora = 'disponible', intervalo
            fin = self.reloj()
            self.repo.finalizar_consulta_vigilancia(fuente, inicio, fin, fin + demora, estado, datos)

    def estado(self):
        ahora = self.reloj()
        filas = self.repo.fuentes_vigilancia() if self.habilitada else {}
        fuentes = {}
        for fuente, (_, consultar) in self.fuentes.items():
            fila = filas.get(fuente, {})
            estado = fila.get('estado', 'pendiente' if self.habilitada else 'deshabilitada')
            if self.habilitada and consultar is None:
                estado = 'sin_configurar'
            proxima = fila.get('proxima_consulta')
            if estado == 'actualizando' and proxima <= ahora:
                estado = 'error'
            fuentes[fuente] = {
                'estado': estado,
                'ultima_consulta': fila.get('ultima_consulta'),
                'ultima_actualizacion': fila.get('ultima_actualizacion'),
                'proxima_consulta': proxima,
            }
        peligro = filas.get('peligro', {}).get('datos')
        if peligro and datetime.fromisoformat(peligro['valido_hasta']) <= ahora:
            peligro = None
            if fuentes['peligro']['estado'] == 'disponible':
                fuentes['peligro']['estado'] = 'pendiente'
        return {'fuentes': fuentes, 'peligro': peligro}
