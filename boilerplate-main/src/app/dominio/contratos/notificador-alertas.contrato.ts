import { Alerta } from '../modelos/alerta.modelo';
export interface INotificadorAlertas { notificar(alerta: Alerta): Promise<void>; }
