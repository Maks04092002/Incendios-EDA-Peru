import { INotificadorAlertas } from '../dominio/contratos/notificador-alertas.contrato';
import { Alerta } from '../dominio/modelos/alerta.modelo';
export class NotificadorAlertasSimulado implements INotificadorAlertas {
  private readonly alertas = new Map<string, Alerta>();
  async notificar(alerta: Alerta): Promise<void> { this.alertas.set(alerta.id, alerta); }
  listar(): readonly Alerta[] { return [...this.alertas.values()]; }
}
