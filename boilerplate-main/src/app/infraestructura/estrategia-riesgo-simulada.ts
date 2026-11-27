import { IEstrategiaEvaluacionRiesgo } from '../dominio/contratos/estrategia-evaluacion-riesgo.contrato';
import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
import { EvaluacionRiesgo } from '../dominio/modelos/evaluacion-riesgo.modelo';
export class EstrategiaRiesgoSimulada implements IEstrategiaEvaluacionRiesgo {
  evaluar(punto: PuntoCalor): EvaluacionRiesgo { return { puntoId: punto.id, nivel: 'NO_EVALUADO', version: 'demo-v1' }; }
}
