export const PERU = [[-81.5, -18.7], [-68.4, 0.1]];
export const VACIO = { type: 'FeatureCollection', features: [] };
export const COLORES = {
  ALTO: '#ff5b48', MEDIO: '#ffb547', BAJO: '#34d6b0',
  NO_EVALUADO: '#94a3b8', PENDIENTE: '#a5b4fc'
};

export function geojson(puntos = [], evaluaciones = []) {
  const porId = new Map(evaluaciones.map(e => [e.punto_id, e.nivel]));
  return { type: 'FeatureCollection', features: puntos
    .filter(p => Number.isFinite(p.latitud) && Number.isFinite(p.longitud) && Math.abs(p.latitud) <= 90 && Math.abs(p.longitud) <= 180)
    .map(p => {
      const nivel = porId.has(p.id) ? (porId.get(p.id) ?? 'NO_EVALUADO') : 'PENDIENTE';
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [p.longitud, p.latitud] },
        properties: { id: p.id, nivel, color: COLORES[nivel] || COLORES.PENDIENTE, fuente: p.fuente || '—',
          fecha: p.fecha || '—', producto: p.producto || '—', confianza: p.confianza ?? 'Sin datos', frp: p.frp ?? 'Sin datos' } };
    }) };
}
