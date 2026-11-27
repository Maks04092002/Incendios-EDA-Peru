import React, { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';

maplibregl.setWorkerUrl(workerUrl);

const PERU = [[-81.5, -18.7], [-68.4, 0.1]];
const VACIO = { type: 'FeatureCollection', features: [] };
const COLORES = {
  ALTO: '#ff5b48', MEDIO: '#ffb547', BAJO: '#34d6b0',
  NO_EVALUADO: '#94a3b8', PENDIENTE: '#a5b4fc'
};
const BASE = {
  version: 8,
  sources: {
    satelite: {
      type: 'raster', tileSize: 256, maxzoom: 8,
      tiles: ['https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg'],
      attribution: '<a href="https://www.earthdata.nasa.gov/data/projects/gibs" target="_blank" rel="noopener">NASA EOSDIS GIBS · Blue Marble</a>'
    },
    calles: {
      type: 'raster', tileSize: 256, maxzoom: 19,
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
    }
  },
  layers: [
    { id: 'fondo', type: 'background', paint: { 'background-color': '#0b1924' } },
    { id: 'base-satelite', type: 'raster', source: 'satelite' },
    { id: 'base-calles', type: 'raster', source: 'calles', layout: { visibility: 'none' } }
  ]
};

function geojson(puntos, evaluaciones) {
  const porId = new Map(evaluaciones.map(e => [e.punto_id, e.nivel]));
  return { type: 'FeatureCollection', features: puntos
    .filter(p => Number.isFinite(p.latitud) && Number.isFinite(p.longitud) && Math.abs(p.latitud) <= 90 && Math.abs(p.longitud) <= 180)
    .map(p => {
      const nivel = porId.get(p.id) || 'PENDIENTE';
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [p.longitud, p.latitud] },
        properties: { id: p.id, nivel, color: COLORES[nivel] || COLORES.PENDIENTE, fuente: p.fuente || '—',
          fecha: p.fecha || '—', producto: p.producto || '—', confianza: p.confianza ?? 'Sin datos', frp: p.frp ?? 'Sin datos' } };
    }) };
}

function detalle(f) {
  const p = f.properties;
  const div = document.createElement('div');
  div.className = 'detalle-punto';
  const titulo = document.createElement('h3');
  titulo.textContent = 'Observación satelital';
  div.append(titulo);
  const campos = [ ['Nivel experimental', p.nivel.replaceAll('_', ' ')], ['Fuente', p.fuente], ['Producto', p.producto],
    ['Fecha UTC', p.fecha], ['Latitud', f.geometry.coordinates[1]], ['Longitud', f.geometry.coordinates[0]],
    ['Confianza', p.confianza], ['FRP', p.frp] ];
  for (const [nombre, valor] of campos) {
    const fila = document.createElement('p');
    const etiqueta = document.createElement('strong'); etiqueta.textContent = `${nombre}: `;
    fila.append(etiqueta, document.createTextNode(String(valor))); div.append(fila);
  }
  const aviso = document.createElement('small');
  aviso.textContent = 'Un punto de calor no confirma un incendio. La evaluación es experimental.';
  div.append(aviso);
  return div;
}

export default function Mapa({ puntos, evaluaciones }) {
  const elemento = useRef(null), mapa = useRef(null), datos = useRef(VACIO);
  const [modo, setModo] = useState('puntos');
  const [base, setBase] = useState('satelite');
  const [listo, setListo] = useState(false), [error, setError] = useState('');
  const features = geojson(puntos, evaluaciones).features;
  const contar = nivel => features.filter(f => f.properties.nivel === nivel).length;

  useEffect(() => {
    let m, resize;
    try {
      m = new maplibregl.Map({ container: elemento.current, style: BASE,
        bounds: PERU, fitBoundsOptions: { padding: 32 }, maxZoom: 18, minZoom: 2, renderWorldCopies: false });
      mapa.current = m;
      m.addControl(new maplibregl.NavigationControl(), 'top-right');
      m.addControl(new maplibregl.FullscreenControl(), 'top-right');
      m.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
      if (typeof ResizeObserver !== 'undefined') { resize = new ResizeObserver(() => m.resize()); resize.observe(elemento.current); }
      m.on('error', () => setError('Algún recurso cartográfico no se pudo cargar. Prueba la otra vista; los datos siguen en la tabla.'));
      m.on('load', () => {
        m.addSource('observaciones', { type: 'geojson', data: datos.current, cluster: true, clusterRadius: 45, clusterMaxZoom: 10 });
        m.addSource('densidad', { type: 'geojson', data: datos.current });
        m.addLayer({ id: 'calor', type: 'heatmap', source: 'densidad', layout: { visibility: 'none' }, paint: {
          'heatmap-weight': 1, 'heatmap-intensity': 1.25,
          'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 3, 22, 12, 45], 'heatmap-opacity': .86,
          'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'], 0, 'rgba(0,0,0,0)', .12, '#2359c4', .35, '#20b8d0', .58, '#ffd44d', .82, '#ff812d', 1, '#e92e32'] } });
        m.addLayer({ id: 'halo', type: 'circle', source: 'observaciones', filter: ['!', ['has', 'point_count']], paint: {
          'circle-color': ['get', 'color'], 'circle-radius': 18, 'circle-opacity': .28, 'circle-blur': .55 } });
        m.addLayer({ id: 'grupos', type: 'circle', source: 'observaciones', filter: ['has', 'point_count'], paint: {
          'circle-color': '#17a7ba', 'circle-radius': ['step', ['get', 'point_count'], 16, 10, 23, 50, 31],
          'circle-opacity': .88, 'circle-stroke-color': '#e6feff', 'circle-stroke-width': 2 } });
        m.addLayer({ id: 'puntos', type: 'circle', source: 'observaciones', filter: ['!', ['has', 'point_count']], paint: {
          'circle-color': ['get', 'color'], 'circle-radius': 7, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.6 } });
        m.on('click', 'grupos', async e => {
          const f = e.features?.[0]; if (!f) return;
          try { const z = await m.getSource('observaciones').getClusterExpansionZoom(f.properties.cluster_id);
            if (mapa.current === m) m.easeTo({ center: f.geometry.coordinates, zoom: z }); } catch { /* fuente actualizada */ }
        });
        m.on('click', 'puntos', e => {
          const f = e.features?.[0]; if (!f) return;
          new maplibregl.Popup({ offset: 12, maxWidth: '310px' }).setLngLat(f.geometry.coordinates).setDOMContent(detalle(f)).addTo(m);
        });
        for (const id of ['grupos', 'puntos']) {
          m.on('mouseenter', id, () => { m.getCanvas().style.cursor = 'pointer'; });
          m.on('mouseleave', id, () => { m.getCanvas().style.cursor = ''; });
        }
        setListo(true);
      });
    } catch { setError('MapLibre no pudo iniciarse. Comprueba WebGL en tu navegador.'); }
    return () => { resize?.disconnect(); mapa.current = null; m?.remove(); };
  }, []);

  useEffect(() => {
    datos.current = geojson(puntos, evaluaciones);
    for (const id of ['observaciones', 'densidad']) mapa.current?.getSource(id)?.setData(datos.current);
  }, [puntos, evaluaciones]);

  useEffect(() => {
    const m = mapa.current; if (!listo || !m) return;
    for (const id of ['grupos', 'puntos', 'halo', 'calor']) m.setLayoutProperty(id, 'visibility', (modo === 'calor' ? id === 'calor' : id !== 'calor') ? 'visible' : 'none');
    m.setLayoutProperty('base-satelite', 'visibility', base === 'satelite' ? 'visible' : 'none');
    m.setLayoutProperty('base-calles', 'visibility', base === 'calles' ? 'visible' : 'none');
  }, [modo, base, listo]);

  const boton = (valor, actual, setter, etiqueta) => <button type="button" disabled={!listo} className={valor === actual ? '' : 'sec'} aria-pressed={valor === actual} onClick={() => { setError(''); setter(valor); }}>{etiqueta}</button>;
  return <div className="mapa-panel">
    <div className="mapa-encabezado"><div><p className="marca">CENTRO DE MONITOREO · PERÚ</p><h3>Observaciones geoespaciales</h3></div><span className="etiqueta-demo">Evaluación experimental</span></div>
    <div className="mapa-barra">
      <div className="acciones">{boton('satelite', base, setBase, 'Satelital')}{boton('calles', base, setBase, 'Calles')}</div>
      <div className="acciones">{boton('puntos', modo, setModo, 'Puntos y grupos')}{boton('calor', modo, setModo, 'Densidad')}
        <button type="button" className="sec" disabled={!listo} onClick={() => mapa.current?.fitBounds(PERU, { padding: 32, bearing: 0, pitch: 0 })}>Centrar Perú</button></div>
    </div>
    <div className="mapa" ref={elemento} aria-label="Mapa de observaciones satelitales"/>
    <div className="mapa-resumen"><span>{features.length} puntos en esta página</span><span>{base === 'satelite' ? 'NASA Blue Marble · mosaico de referencia (no en vivo)' : 'OpenStreetMap · vista de calles'}</span></div>
    {error && <p className="error mapa-error" role="status">{error}</p>}
    {modo === 'puntos' ? <div className="leyenda">{Object.entries(COLORES).map(([n,c]) => <span key={n}><i style={{ background: c }}/>{n.replaceAll('_', ' ')} <b>{contar(n)}</b></span>)}<span><i style={{ background: '#17a7ba' }}/>Grupo (clic para ampliar)</span></div> : <div className="leyenda"><span className="gradiente-calor"/> Menor → mayor densidad de observaciones visibles. No indica probabilidad de incendio.</div>}
  </div>;
}
