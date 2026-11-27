import { FIRMSIngestionService } from '../aplicacion/ingesta-satelital.caso-uso';
import { RegistrarPuntoCalorCasoUso } from '../aplicacion/registrar-punto-calor.caso-uso';
import { EvaluadorRiesgoService, ProcesarPuntoCalorUseCase } from '../aplicacion/procesar-punto-calor.caso-uso';
import { ConsultarPuntosCalorCasoUso } from '../aplicacion/consultar-puntos-calor.caso-uso';
import { GestionarAlertasCasoUso } from '../aplicacion/gestionar-alertas.caso-uso';
import { EvaluacionRiesgo } from '../dominio/modelos/evaluacion-riesgo.modelo';
import { FuenteSatelitalSimulada } from './fuente-satelital-simulada';
import { RepositorioPuntosCalorMemoria } from './repositorio-puntos-calor-memoria';
import { EstrategiaRiesgoSimulada } from './estrategia-riesgo-simulada';
import { BrokerEventosMemoria } from './broker-eventos-memoria';
import { NotificadorAlertasSimulado } from './notificador-alertas-simulado';
// Raíz de composición: aquí se eligen las implementaciones de demostración.
export function crearDemo() {
  const broker = new BrokerEventosMemoria();
  const repo = new RepositorioPuntosCalorMemoria();
  const notificador = new NotificadorAlertasSimulado();
  const evaluaciones = new Map<string, EvaluacionRiesgo>();
  const registro = new RegistrarPuntoCalorCasoUso(repo);
  const procesar = new ProcesarPuntoCalorUseCase(new EvaluadorRiesgoService(new EstrategiaRiesgoSimulada()), broker);
  const alertas = new GestionarAlertasCasoUso(notificador);
  broker.suscribir('PuntoCalorDetectado', async evento => { if (evento.tipo === 'PuntoCalorDetectado') await registro.ejecutar(evento.datos); });
  broker.suscribir('PuntoCalorDetectado', async evento => { if (evento.tipo === 'PuntoCalorDetectado') await procesar.ejecutar(evento.datos); });
  broker.suscribir('EvaluacionRiesgoCalculada', async evento => { if (evento.tipo === 'EvaluacionRiesgoCalculada') evaluaciones.set(evento.datos.puntoId, evento.datos); });
  broker.suscribir('AlertaGenerada', async evento => { if (evento.tipo === 'AlertaGenerada') await alertas.ejecutar(evento.datos); });
  return { ingesta: new FIRMSIngestionService(new FuenteSatelitalSimulada(), broker), consulta: new ConsultarPuntosCalorCasoUso(repo),
    evaluaciones: () => [...evaluaciones.values()], alertas: () => notificador.listar(), broker };
}
