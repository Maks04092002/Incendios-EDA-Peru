import { useEffect, useState } from 'react';
import { json } from './api.js';
import { ayerEnPeru } from './Vigilancia.jsx';

export const PAGINA = 100;
export const SIN_FILAS = Object.freeze([]);

export function filtrosIniciales() {
  return { fuente: '', desde: ayerEnPeru(), hasta: '', territorio: null };
}

export function parametros(filtros) {
  const query = new URLSearchParams();
  if (filtros.fuente) query.set('fuente', filtros.fuente);
  if (filtros.desde) query.set('desde', filtros.desde + 'T00:00:00-05:00');
  if (filtros.hasta) query.set('hasta', filtros.hasta + 'T23:59:59.999999-05:00');
  for (const [lado, valor] of Object.entries(filtros.territorio ?? {})) query.set(lado, String(valor));
  return query;
}

export function cajaConsulta(limites) {
  const caja = {
    oeste: Math.max(-180, limites.getWest()),
    este: Math.min(180, limites.getEast()),
    sur: Math.max(-90, limites.getSouth()),
    norte: Math.min(90, limites.getNorth()),
  };
  if (!Object.values(caja).every(Number.isFinite) || caja.oeste >= caja.este || caja.sur >= caja.norte) return null;
  return Object.fromEntries(Object.entries(caja).map(([lado, valor]) => [lado, Number(valor.toFixed(4))]));
}

export function puntosPorDia(puntos) {
  const fecha = new Intl.DateTimeFormat('es-PE', { timeZone: 'America/Lima', dateStyle: 'medium' });
  const grupos = new Map();
  for (const punto of puntos) {
    const instante = new Date(punto.fecha);
    if (!Number.isFinite(+instante)) continue;
    const dia = fecha.format(instante);
    grupos.set(dia, (grupos.get(dia) ?? 0) + 1);
  }
  return Array.from(grupos);
}

export function useConsulta(ruta, token, revision, sesionVencida) {
  const [estado, setEstado] = useState(null);
  useEffect(() => {
    if (!ruta || !token) return;
    const controlador = new AbortController();
    const peticion = { ruta, token, revision };
    json(ruta, token, { signal: controlador.signal }).then(datos => {
      if (!controlador.signal.aborted) setEstado({ ...peticion, datos, error: '', leido: new Date() });
    }).catch(error => {
      if (controlador.signal.aborted) return;
      if (error.status === 401) { sesionVencida(); return; }
      setEstado(anterior => ({
        ...peticion,
        datos: anterior?.ruta === ruta && anterior.token === token ? anterior.datos : undefined,
        leido: anterior?.ruta === ruta && anterior.token === token ? anterior.leido : undefined,
        error: error.message,
      }));
    });
    return () => controlador.abort();
  }, [ruta, token, revision, sesionVencida]);

  const mismaRuta = ruta && estado?.ruta === ruta && estado.token === token;
  return {
    datos: mismaRuta ? estado.datos : undefined,
    error: mismaRuta && estado.revision === revision ? estado.error : '',
    leido: mismaRuta ? estado.leido : undefined,
    cargando: Boolean(ruta && token && (!mismaRuta || estado.revision !== revision)),
  };
}
