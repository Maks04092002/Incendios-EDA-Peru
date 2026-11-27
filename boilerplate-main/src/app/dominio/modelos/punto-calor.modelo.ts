// Observación de demostración; no representa un incendio confirmado.
export class PuntoCalor {
  constructor(
    public readonly id: string,
    public readonly latitud: number,
    public readonly longitud: number,
    public readonly fechaUtc: string,
    public readonly fuente: 'SIMULADA',
  ) {
    if (!id.trim()) throw new Error('Identificador obligatorio');
    if (!Number.isFinite(latitud) || latitud < -90 || latitud > 90) throw new Error('Latitud inválida');
    if (!Number.isFinite(longitud) || longitud < -180 || longitud > 180) throw new Error('Longitud inválida');
    if (!fechaUtc.endsWith('Z') || !Number.isFinite(Date.parse(fechaUtc))) throw new Error('Fecha UTC inválida');
    if (fuente !== 'SIMULADA') throw new Error('Solo se admiten datos simulados en este esqueleto');
  }
}
