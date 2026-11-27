import { PuntoCalor } from '../modelos/punto-calor.modelo';
import { EvaluacionRiesgo } from '../modelos/evaluacion-riesgo.modelo';
export interface IEstrategiaEvaluacionRiesgo { evaluar(punto: PuntoCalor): EvaluacionRiesgo; }
