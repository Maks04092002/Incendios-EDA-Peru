const ENDPOINT = 'https://api.open-meteo.com/v1/forecast';
const TTL = 15 * 60_000;
const HISTORIAL = 3 * 60 * 60_000;
const ESPERA = 7_000;
const cache = new Map();
let pausaHasta = 0;

export const CAMPOS = {
  temperatura: 'temperature_2m', humedad: 'relative_humidity_2m',
  viento: 'wind_speed_10m', direccion: 'wind_direction_10m',
  lluvia: 'precipitation', presion: 'surface_pressure', nubes: 'cloud_cover',
};
export const HORAS = ['temperature_2m', 'precipitation_probability', 'wind_speed_10m'];
export const DIAS = ['temperature_2m_min', 'temperature_2m_max', 'precipitation_sum'];

export function horasFuturas(datos) {
  const ahora = datos.current.time;
  return (datos.hourly?.time ?? []).flatMap((fecha, indice) =>
    fecha > ahora ? [{fecha, indice}] : []).slice(0, 12);
}

export async function pronostico(punto, signal) {
  if (signal.aborted) throw signal.reason;
  const clave = `${punto.latitud},${punto.longitud}`;
  const existente = cache.get(clave);
  if (existente && Date.now() - existente.recibido < TTL) return existente;

  const controller = new AbortController();
  const cancelar = () => controller.abort();
  const temporizador = setTimeout(cancelar, ESPERA);
  signal.addEventListener('abort', cancelar, {once:true});
  try {
    if (Date.now() < pausaHasta) throw new Error('Servicio temporalmente limitado.');
    const params = new URLSearchParams({
      latitude:punto.latitud, longitude:punto.longitud, timezone:'America/Lima', forecast_days:5,
      current:Object.values(CAMPOS).join(','), hourly:HORAS.join(','), daily:DIAS.join(','),
    });
    const respuesta = await fetch(ENDPOINT + '?' + params, {signal:controller.signal, credentials:'omit'});
    if (respuesta.status === 429) pausaHasta = Date.now() + Math.max(60, Number(respuesta.headers.get('Retry-After')) || 0) * 1000;
    if (!respuesta.ok) throw new Error('El proveedor respondió HTTP ' + respuesta.status + '.');
    const datos = await respuesta.json();
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(datos.current?.time ?? '') ||
        !Object.values(CAMPOS).some(campo => Number.isFinite(datos.current[campo]))) throw new Error('Respuesta meteorológica incompleta.');
    const lectura = {datos, recibido:Date.now()};
    if (signal.aborted) throw signal.reason;
    cache.delete(clave);
    if (cache.size >= 24) cache.delete(cache.keys().next().value);
    cache.set(clave, lectura);
    return lectura;
  } catch (error) {
    if (signal.aborted) throw signal.reason;
    if (existente && Date.now() - existente.recibido < HISTORIAL) return {...existente, anterior:true};
    if (controller.signal.aborted) throw new Error('Se agotó el tiempo de espera.');
    throw error;
  } finally {
    clearTimeout(temporizador);
    signal.removeEventListener('abort', cancelar);
  }
}
