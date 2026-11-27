import { IPuntoCalorRepository } from '../dominio/contratos/punto-calor-repository.contrato';
import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
export class RepositorioPuntosCalorMemoria implements IPuntoCalorRepository {
  private readonly puntos = new Map<string, PuntoCalor>();
  async guardar(punto: PuntoCalor): Promise<void> { if (!this.puntos.has(punto.id)) this.puntos.set(punto.id, punto); }
  async buscarPorId(id: string): Promise<PuntoCalor | undefined> { return this.puntos.get(id); }
  async listar(): Promise<readonly PuntoCalor[]> { return [...this.puntos.values()]; }
}
