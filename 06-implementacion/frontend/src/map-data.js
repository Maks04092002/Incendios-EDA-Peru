export const PERU = [[-81.5, -18.7], [-68.4, 0.1]];
export const VACIO = { type: 'FeatureCollection', features: [] };
export const COLORES = {
  OBSERVADO: '#ed5d31',
  ALTO: '#ff5b48', MEDIO: '#ffb547', BAJO: '#34d6b0',
  NO_EVALUADO: '#94a3b8', PENDIENTE: '#a5b4fc'
};
export const NIVELES_PELIGRO = {
  alto: { nombre: 'Alto', color: '#eac16c' },
  muy_alto: { nombre: 'Muy alto', color: '#e4914d' },
  extremo: { nombre: 'Extremo', color: '#d85267' }
};

export function geojson(puntos = [], evaluaciones = []) {
  const porId = new Map(evaluaciones.map(e => [e.punto_id, e.nivel]));
  return { type: 'FeatureCollection', features: puntos
    .filter(p => Number.isFinite(p.latitud) && Number.isFinite(p.longitud) && Math.abs(p.latitud) <= 90 && Math.abs(p.longitud) <= 180)
    .map(p => {
      const observado = p.fuente === 'SERFOR' || p.fuente === 'NASA_FIRMS';
      const nivel = observado ? 'OBSERVADO' : porId.has(p.id) ? (porId.get(p.id) ?? 'NO_EVALUADO') : 'PENDIENTE';
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [p.longitud, p.latitud] },
        properties: { id: p.id, nivel, color: COLORES[nivel] || COLORES.PENDIENTE, fuente: p.fuente || '—',
          fecha: p.fecha || '—', dia: p.original?.fecha_precision === 'dia',
          localidad: [...new Set([p.original?.distrito, p.original?.provincia, p.original?.departamento].filter(Boolean))].join(', '),
          producto: p.producto || '—', confianza: p.confianza ?? 'Sin datos', frp: p.frp ?? 'Sin datos' } };
    }) };
}

export function geojsonPeligro(zonas = []) {
  const features = [];
  for (const zona of zonas) {
    const nivel = NIVELES_PELIGRO[zona.nivel];
    const { latitud, longitud, geometria } = zona;
    if (!nivel || !Number.isFinite(latitud) || !Number.isFinite(longitud)) continue;
    const [[oeste, sur], [este, norte]] = PERU;
    if (latitud < sur || latitud > norte || longitud < oeste || longitud > este) continue;
    const poligono = geometria && ['Polygon', 'MultiPolygon'].includes(geometria.type);
    features.push({
      type: 'Feature',
      geometry: poligono ? geometria : { type: 'Point', coordinates: [longitud, latitud] },
      properties: {
        nombre: zona.nombre, nivel: nivel.nombre, color: nivel.color,
        rango: zona.rango ?? '', valor: zona.valor ?? '', latitud, longitud
      }
    });
  }
  return { type: 'FeatureCollection', features };
}
