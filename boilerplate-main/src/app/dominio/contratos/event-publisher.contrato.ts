import { Evento } from '../modelos/evento.modelo';
export interface IEventPublisher { publicar(evento: Evento): Promise<void>; }
