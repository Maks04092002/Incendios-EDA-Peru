import { IEventPublisher } from '../dominio/contratos/event-publisher.contrato';
import { Evento } from '../dominio/modelos/evento.modelo';
type Consumidor = (evento: Evento) => Promise<void>;
// Publish/Subscribe local de ensayo. No es RabbitMQ ni garantiza entrega durable.
export class BrokerEventosMemoria implements IEventPublisher {
  private readonly consumidores = new Map<Evento['tipo'], Consumidor[]>();
  suscribir(tipo: Evento['tipo'], consumidor: Consumidor): void {
    const lista = this.consumidores.get(tipo) ?? [];
    lista.push(consumidor);
    this.consumidores.set(tipo, lista);
  }
  async publicar(evento: Evento): Promise<void> {
    for (const consumidor of this.consumidores.get(evento.tipo) ?? []) await consumidor(evento);
  }
}
