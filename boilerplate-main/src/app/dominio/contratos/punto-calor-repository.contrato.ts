import { PuntoCalor } from '../modelos/punto-calor.modelo';
export interface IPuntoCalorRepository {
  guardar(punto: PuntoCalor): Promise<void>;
  buscarPorId(id: string): Promise<PuntoCalor | undefined>;
  listar(): Promise<readonly PuntoCalor[]>;
}
