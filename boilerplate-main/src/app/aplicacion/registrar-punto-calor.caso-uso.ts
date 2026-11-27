import { IPuntoCalorRepository } from '../dominio/contratos/punto-calor-repository.contrato';
import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
// M2: persistencia independiente de la evaluación.
export class RegistrarPuntoCalorCasoUso {
  constructor(private repositorio: IPuntoCalorRepository) {}
  async ejecutar(punto: PuntoCalor): Promise<void> { await this.repositorio.guardar(punto); }
}
