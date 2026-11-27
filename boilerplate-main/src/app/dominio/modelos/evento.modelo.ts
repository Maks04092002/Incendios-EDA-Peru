import { PuntoCalor } from './punto-calor.modelo';
import { EvaluacionRiesgo } from './evaluacion-riesgo.modelo';
import { Alerta } from './alerta.modelo';
export type Evento =
  | { readonly tipo: 'PuntoCalorDetectado'; readonly datos: PuntoCalor }
  | { readonly tipo: 'EvaluacionRiesgoCalculada'; readonly datos: EvaluacionRiesgo }
  | { readonly tipo: 'AlertaGenerada'; readonly datos: Alerta };
