import { PuntoCalor } from '../modelos/punto-calor.modelo';
export interface IFuenteSatelital { obtener(): Promise<readonly PuntoCalor[]>; }
