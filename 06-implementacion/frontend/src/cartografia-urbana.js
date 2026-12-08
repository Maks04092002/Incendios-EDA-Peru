const API = 'https://api.maptiler.com';
const KEY = import.meta.env?.VITE_MAPTILER_API_KEY?.trim();

const ORIGEN = import.meta.env?.VITE_MAPTILER_ORIGIN?.trim();

export function origenMapTilerPermitido(ubicacion, configurado) {
  if (!configurado) return ['localhost','127.0.0.1','[::1]'].includes(ubicacion.hostname);
  try {
    const destino = new URL(configurado);
    return destino.protocol==='https:' && !destino.username && !destino.password
      && destino.href===destino.origin+'/' && destino.origin===ubicacion.origin;
  } catch {
    return false;
  }
}

export const MAPTILER_DISPONIBLE = typeof KEY==='string' && /^[A-Za-z0-9_-]{6,128}$/.test(KEY)
  && origenMapTilerPermitido(window.location,ORIGEN);

export function finPausaCuota(retryAfter, ahora=Date.now()) {
  const segundos = /^\d+$/.test(retryAfter ?? '') ? Number(retryAfter) : NaN;
  const propuesta = Number.isFinite(segundos) ? ahora+segundos*1000 : Date.parse(retryAfter ?? '');
  return Number.isFinite(propuesta) ? Math.max(ahora+60_000,propuesta) : ahora+60_000;
}
export const CAPAS_URBANAS = {
  urbano:'/tiles/satellite-v2/tiles.json',
  hibrido:'/maps/hybrid/256/tiles.json',
};
const CREDITOS = '© <a href="https://www.maptiler.com/copyright/" target="_blank" rel="noopener">MapTiler</a>';

export function interpretarTileJSON(datos, modo) {
  const {tiles,minzoom=0,maxzoom,bounds,scheme='xyz'}=datos;
  if (!Array.isArray(tiles) || !tiles.length || !Number.isInteger(minzoom) || !Number.isInteger(maxzoom) ||
      minzoom<0 || maxzoom<minzoom || maxzoom>24 || !['xyz','tms'].includes(scheme)) {
    throw new Error('El proveedor devolvió parámetros cartográficos incompatibles.');
  }
  if (!tiles.every(plantilla => typeof plantilla==='string' && plantilla.startsWith(API+'/') &&
      ['{z}','{x}','{y}'].every(fragmento=>plantilla.includes(fragmento)))) {
    throw new Error('La respuesta incluyó direcciones de teselas incompatibles.');
  }
  const atribucion=document.createElement('span');
  const plantilla=document.createElement('template');
  plantilla.innerHTML=String(datos.attribution ?? '');
  const credito=plantilla.content.textContent;
  atribucion.textContent=credito.replace(/©\s*MapTiler\b|©\s*OpenStreetMap contributors/gi,' ').trim();
  const osm=modo==='hibrido' || /OpenStreetMap contributors/i.test(credito)
    ? ' · © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>' : '';
  return {
    type:'raster', tileSize:256, tiles, minzoom,maxzoom,scheme,
    ...(Array.isArray(bounds) && bounds.length===4 && bounds.every(Number.isFinite) ? {bounds} : {}),
    attribution:CREDITOS+osm+(atribucion.textContent.trim()?' · '+atribucion.innerHTML:''),
  };
}

export async function fuenteUrbana(modo, signal) {
  const ruta=CAPAS_URBANAS[modo];
  if (!MAPTILER_DISPONIBLE || !ruta) throw new Error('Falta configurar la clave local de MapTiler.');
  const respuesta=await fetch(API+ruta+'?key='+encodeURIComponent(KEY),{signal,credentials:'omit'});
  if (!respuesta.ok) {
    const error = new Error('HTTP '+respuesta.status);
    error.status = respuesta.status;
    if (respuesta.status===429) error.pausaHasta=finPausaCuota(respuesta.headers.get('Retry-After'));
    throw error;
  }
  return interpretarTileJSON(await respuesta.json(),modo);
}
