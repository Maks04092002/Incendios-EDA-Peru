import { IPuntoCalorRepository } from '../dominio/contratos/punto-calor-repository.contrato';
// M4: consulta local; WebGIS y API REST están pendientes.
export class ConsultarPuntosCalorCasoUso {
  constructor(private repositorio: IPuntoCalorRepository) {}
  ejecutar() { return this.repositorio.listar(); }
}
