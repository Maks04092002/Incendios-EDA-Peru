// Contrato de una alerta de ensayo, no una advertencia operativa.
export interface Alerta {
  readonly id: string;
  readonly puntoId: string;
  readonly mensaje: string;
  readonly simulada: true;
}
