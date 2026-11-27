import { INotificadorAlertas } from '../dominio/contratos/notificador-alertas.contrato';
import { Alerta } from '../dominio/modelos/alerta.modelo';
// M5: puerto de notificación. Solo se utiliza con eventos de ensayo.
export class GestionarAlertasCasoUso {
  constructor(private notificador: INotificadorAlertas) {}
  ejecutar(alerta: Alerta): Promise<void> { return this.notificador.notificar(alerta); }
}
