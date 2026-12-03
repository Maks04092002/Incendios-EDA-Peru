import React, { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';

maplibregl.setWorkerUrl(workerUrl);

import { PERU, VACIO, COLORES, geojson } from './map-data.js';

const COLOR_GRUPO = '#315c48';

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
          'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'], 0, 'rgba(49,92,72,0)', .2, '#dce9df', .5, '#a3c1ad', .75, '#548168', 1, '#214635'] } });
        m.addLayer({ id: 'halo', type: 'circle', source: 'observaciones', filter: ['!', ['has', 'point_count']], paint: {
          'circle-color': ['get', 'color'], 'circle-radius': 18, 'circle-opacity': .28, 'circle-blur': .55 } });
        m.addLayer({ id: 'grupos', type: 'circle', source: 'observaciones', filter: ['has', 'point_count'], paint: {
          'circle-color': COLOR_GRUPO, 'circle-radius': ['step', ['get', 'point_count'], 16, 10, 23, 50, 31],
          'circle-opacity': .92, 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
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
  return <div className="mapa-panel" aria-labelledby="titulo-mapa">
    <div className="mapa-encabezado"><h2 id="titulo-mapa">Mapa de observaciones</h2></div>
    <div className="mapa-barra">
      <div className="mapa-opciones" role="group" aria-label="Capa base">{boton('satelite', base, setBase, 'Satelital')}{boton('calles', base, setBase, 'Calles')}</div>
      <div className="mapa-opciones" role="group" aria-label="Representación">{boton('puntos', modo, setModo, 'Puntos y grupos')}{boton('calor', modo, setModo, 'Densidad')}</div>
      <button type="button" className="sec centrar-mapa" disabled={!listo} onClick={() => mapa.current?.fitBounds(PERU, { padding: 32, bearing: 0, pitch: 0 })}>Centrar Perú</button>
    </div>
    <div className="mapa" ref={elemento} aria-label="Mapa de observaciones satelitales"/>
    <div className="mapa-resumen"><span>{features.length} {features.length === 1 ? 'punto visible' : 'puntos visibles'}</span><span>{base === 'satelite' ? 'Mosaico de referencia NASA Blue Marble' : 'Vista de calles de OpenStreetMap'}</span></div>
    {error && <p className="error mapa-error" role="status">{error}</p>}
    {modo === 'puntos' ? <div className="leyenda">{Object.entries(COLORES).map(([n,c]) => <span key={n}><i aria-hidden="true" style={{ background: c }}/>{n[0] + n.slice(1).toLowerCase().replaceAll('_', ' ')} <b>{contar(n)}</b></span>)}<span><i aria-hidden="true" style={{ background: COLOR_GRUPO }}/>Grupo (clic para ampliar)</span></div> : <div className="leyenda"><span className="escala-calor" aria-hidden="true"><i/><i/><i/><i/></span> De menor a mayor densidad de observaciones visibles. No indica probabilidad de incendio.</div>}
  </div>;
}
