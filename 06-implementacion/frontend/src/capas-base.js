const NASA = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best';
const CREDITOS_NASA = 'https://www.earthdata.nasa.gov/data/projects/gibs';
const MERCATOR = [-180, -85.051129, 180, 85.051129];
const ENTORNO_PERU = [-85, -22, -63, 5];

function rasterGibs(producto, nivel, formato, credito, {minzoom = 0, bounds = MERCATOR} = {}) {
  return {
    type: 'raster', scheme: 'xyz', tileSize: 256, minzoom, maxzoom: nivel, bounds,
    // WMTS ordena fila antes que columna. MapLibre interpola y antes de x.
    tiles: [`${NASA}/${producto}/GoogleMapsCompatible_Level${nivel}/{z}/{y}/{x}.${formato}`],
    attribution: `<a href="${CREDITOS_NASA}" target="_blank" rel="noopener">NASA EOSDIS GIBS · ${credito}</a>`,
  };
}

export const BASES = {
  satelite: 'Landsat histórico · NASA GIBS',
  blue: 'Blue Marble · NASA GIBS',
  urbano: 'Satélite urbano · MapTiler',
  hibrido: 'Híbrido urbano · MapTiler',
  calles: 'Calles · OpenStreetMap',
  relieve: 'Relieve · NASA SRTM',
  local: 'Contorno local · Natural Earth',
};

export const RASTER = {
  satelite: rasterGibs('BlueMarble_NextGeneration/default', 8, 'jpeg', 'Blue Marble'),
  landsat: rasterGibs('Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual/default/2000-12-01',
    12, 'jpeg', 'Landsat WELD (2000)', {minzoom: 9, bounds: ENTORNO_PERU}),
  relieve: rasterGibs('SRTM_Color_Index/default', 12, 'png', 'SRTM'),
  calles: {
    type: 'raster', scheme: 'xyz', tileSize: 256, minzoom: 0, maxzoom: 19, bounds: MERCATOR,
    tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  },
};

export function fuenteDelError({sourceId, error}) {
  if (sourceId) return Object.hasOwn(RASTER, sourceId) ? sourceId : null;
  const url = error?.url ?? '';
  if (url.includes('tile.openstreetmap.org/')) return 'calles';
  if (!url.includes('gibs.earthdata.nasa.gov/')) return null;
  return Object.keys(RASTER).find(id => RASTER[id].tiles.some(plantilla => url.startsWith(plantilla.split('{z}')[0]))) ?? null;
}
