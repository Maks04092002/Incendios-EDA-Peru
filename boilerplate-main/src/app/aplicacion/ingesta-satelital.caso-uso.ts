import { IFuenteSatelital } from '../dominio/contratos/fuente-satelital.contrato';
import { IEventPublisher } from '../dominio/contratos/event-publisher.contrato';
// M1: orquesta la fuente y publica observaciones normalizadas.
export class FIRMSIngestionService {
  constructor(private fuente: IFuenteSatelital, private eventos: IEventPublisher) {}
  async ejecutar(): Promise<void> {
    for (const punto of await this.fuente.obtener()) {
      await this.eventos.publicar({ tipo: 'PuntoCalorDetectado', datos: punto });
    }
  }
}
