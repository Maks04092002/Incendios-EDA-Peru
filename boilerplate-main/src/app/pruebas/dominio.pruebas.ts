import { PuntoCalor } from '../dominio/modelos/punto-calor.modelo';
import { crearDemo } from '../infraestructura/composicion-demo';
import { BrokerEventosMemoria } from '../infraestructura/broker-eventos-memoria';
import { FuenteSatelitalSimulada } from '../infraestructura/fuente-satelital-simulada';
import { RepositorioPuntosCalorMemoria } from '../infraestructura/repositorio-puntos-calor-memoria';
function igual(actual: unknown, esperado: unknown): void {
  if (actual !== esperado) throw new Error(`Esperado ${esperado}; obtenido ${actual}`);
}
function rechaza(fn: () => unknown): void {
  let fallo = false; try { fn(); } catch { fallo = true; } igual(fallo, true);
}
async function main() {
  const fecha = '2026-01-01T00:00:00Z';
  const punto = new PuntoCalor('P1', -13, -74, fecha, 'SIMULADA');
  igual(punto.id, 'P1'); console.log('OK: modelo de observación');
  rechaza(() => new PuntoCalor('P', 91, 0, fecha, 'SIMULADA')); console.log('OK: latitud inválida');
  rechaza(() => new PuntoCalor('P', 0, NaN, fecha, 'SIMULADA')); console.log('OK: longitud no finita');
  rechaza(() => new PuntoCalor('P', 0, 0, 'incorrecta', 'SIMULADA')); console.log('OK: fecha inválida');
  rechaza(() => new PuntoCalor(' ', 0, 0, fecha, 'SIMULADA')); console.log('OK: ID vacío');
  const repo = new RepositorioPuntosCalorMemoria();
  await repo.guardar(punto); await repo.guardar(punto); igual((await repo.listar()).length, 1); igual(await repo.buscarPorId('P1'), punto); console.log('OK: repositorio sin duplicados');
  const broker = new BrokerEventosMemoria(); let recibidos = 0;
  broker.suscribir('PuntoCalorDetectado', async () => { recibidos++; });
  broker.suscribir('PuntoCalorDetectado', async () => { recibidos++; });
  await broker.publicar({ tipo: 'PuntoCalorDetectado', datos: punto }); igual(recibidos, 2); console.log('OK: dos suscriptores');
  const fuente = new FuenteSatelitalSimulada(); igual((await fuente.obtener()).length, 2); console.log('OK: fuente simulada');
  const demo = crearDemo(); await demo.ingesta.ejecutar(); igual((await demo.consulta.ejecutar()).length, 2); console.log('OK: ingesta y persistencia local');
  igual(demo.evaluaciones().length, 2); igual(demo.evaluaciones()[0].nivel, 'NO_EVALUADO'); console.log('OK: evaluación no operativa');
  await demo.ingesta.ejecutar(); igual((await demo.consulta.ejecutar()).length, 2); igual(demo.evaluaciones().length, 2); console.log('OK: repetición sin duplicados locales');
  igual(demo.alertas().length, 0); console.log('OK: no se generan alertas automáticamente');
  await demo.broker.publicar({ tipo: 'AlertaGenerada', datos: { id: 'A-DEMO', puntoId: 'DEMO-01', mensaje: 'Ensayo local', simulada: true } });
  igual(demo.alertas().length, 1); console.log('OK: notificación simulada');
  console.log('13 comprobaciones superadas');
}
void main();
