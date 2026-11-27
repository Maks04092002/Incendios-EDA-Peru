import { IEstrategiaEvaluacionRiesgo } from '../dominio/contratos/estrategia-evaluacion-riesgo.contrato';
import { IEventPublisher } from '../dominio/contratos/event-publisher.contrato';
import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
import { EvaluacionRiesgo } from '../dominio/modelos/evaluacion-riesgo.modelo';
// M3: no hay umbrales de riesgo validados en Sprint 1.
export class EvaluadorRiesgoService {
  constructor(private estrategia: IEstrategiaEvaluacionRiesgo) {}
  evaluarRiesgo(punto: PuntoCalor): EvaluacionRiesgo { return this.estrategia.evaluar(punto); }
}
export class ProcesarPuntoCalorUseCase {
  constructor(private evaluador: EvaluadorRiesgoService, private eventos: IEventPublisher) {}
  async ejecutar(punto: PuntoCalor): Promise<void> {
    await this.eventos.publicar({ tipo: 'EvaluacionRiesgoCalculada', datos: this.evaluador.evaluarRiesgo(punto) });
    // No se genera AlertaGenerada automáticamente: reglas aún no aprobadas.
  }
}
