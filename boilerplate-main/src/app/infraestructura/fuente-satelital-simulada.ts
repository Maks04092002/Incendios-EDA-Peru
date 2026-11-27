import { IFuenteSatelital } from '../dominio/contratos/fuente-satelital.contrato';
import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
// Adapter local: datos inventados para pruebas, no descargados de NASA FIRMS.
export class FuenteSatelitalSimulada implements IFuenteSatelital {
  async obtener(): Promise<readonly PuntoCalor[]> {
    return [new PuntoCalor('DEMO-01', -13.16, -74.22, '2026-01-01T00:00:00Z', 'SIMULADA'),
            new PuntoCalor('DEMO-02', -13.10, -74.30, '2026-01-01T00:00:00Z', 'SIMULADA')];
  }
}
