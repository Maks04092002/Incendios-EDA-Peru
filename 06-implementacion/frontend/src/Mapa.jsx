import React, { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';

maplibregl.setWorkerUrl(workerUrl);

import { PERU, VACIO, COLORES, NIVELES_PELIGRO, geojson, geojsonPeligro } from './map-data.js';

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

function detalle(titulo, campos, nota) {
  const div = document.createElement('div');
  div.className = 'detalle-punto';
  const encabezado = document.createElement('h3');
  encabezado.textContent = titulo;
  div.append(encabezado);
  for (const [nombre, valor] of campos) {
    const fila = document.createElement('p');
    const etiqueta = document.createElement('strong'); etiqueta.textContent = `${nombre}: `;
    fila.append(etiqueta, document.createTextNode(String(valor))); div.append(fila);
  }
  const aviso = document.createElement('small');
  aviso.textContent = nota;
  div.append(aviso);
  return div;
}

function detallePunto(f) {
  const p = f.properties;
  const campos = [['Fuente', p.fuente], ['Producto', p.producto], [p.dia ? 'Fecha (Perú)' : 'Fecha UTC', p.dia ? p.fecha.slice(0, 10) : p.fecha],
    ['Latitud', f.geometry.coordinates[1]], ['Longitud', f.geometry.coordinates[0]]];
  if (p.localidad) campos.unshift(['Ubicación', p.localidad]);
  if (p.confianza !== 'Sin datos') campos.push(['Confianza de detección', p.confianza]);
  if (p.frp !== 'Sin datos') campos.push(['Potencia radiativa (MW)', p.frp]);
  if (p.nivel !== 'OBSERVADO') campos.push(['Evaluación experimental', p.nivel.toLowerCase().replaceAll('_', ' ')]);
  return detalle('Punto de calor', campos, 'Anomalía térmica que requiere verificación en campo.');
}

function detallePeligro({ properties: zona }) {
  const campos = [['Área', zona.nombre], ['Peligro', zona.nivel], ['Fuente', 'SENAMHI']];
  if (zona.rango) campos.push(['Rango percentil FWI', zona.rango]);
  if (zona.valor !== '') campos.push(['Índice FWI', zona.valor]);
  return detalle('Peligro meteorológico de incendio', campos,
    'Condiciones que favorecen la propagación de incendios. Producto experimental de SENAMHI.');
}

export default function Mapa({ puntos, evaluaciones, zonas, verFocos = true, verPeligro = true }) {
  const elemento = useRef(null), mapa = useRef(null), datos = useRef(VACIO), peligro = useRef(VACIO);
  const popup = useRef(null);
  const [modo, setModo] = useState('puntos');
  const [base, setBase] = useState('satelite');
  const [listo, setListo] = useState(false), [error, setError] = useState('');
  const features = geojson(puntos, evaluaciones).features;
  const areas = geojsonPeligro(zonas).features;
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
        m.addSource('peligro', { type: 'geojson', data: peligro.current });
        m.addSource('observaciones', { type: 'geojson', data: datos.current, cluster: true, clusterRadius: 45, clusterMaxZoom: 10 });
        m.addSource('densidad', { type: 'geojson', data: datos.current });
        m.addLayer({ id: 'peligro-area', type: 'fill', source: 'peligro', filter: ['==', ['geometry-type'], 'Polygon'], paint: {
          'fill-color': ['get', 'color'], 'fill-opacity': .34 } });
        m.addLayer({ id: 'peligro-borde', type: 'line', source: 'peligro', filter: ['==', ['geometry-type'], 'Polygon'], paint: {
          'line-color': ['get', 'color'], 'line-width': 1.3, 'line-opacity': .9 } });
        m.addLayer({ id: 'peligro-centro', type: 'circle', source: 'peligro', filter: ['==', ['geometry-type'], 'Point'], paint: {
          'circle-color': ['get', 'color'], 'circle-stroke-color': ['get', 'color'],
          'circle-radius': 11, 'circle-opacity': .34, 'circle-stroke-width': 1.3 } });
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
          mostrarDetalle(f.geometry.coordinates, detallePunto(f));
        });
        const mostrarDetalle = (coordenadas, contenido) => {
          popup.current?.remove();
          popup.current = new maplibregl.Popup({ offset: 12, maxWidth: '300px' })
            .setLngLat(coordenadas).setDOMContent(contenido).addTo(m);
        };
        for (const id of ['peligro-area', 'peligro-centro']) {
          m.on('click', id, e => {
            const f = e.features?.[0];
            if (!f || m.queryRenderedFeatures(e.point, { layers: ['grupos', 'puntos'] }).length) return;
            mostrarDetalle(e.lngLat, detallePeligro(f));
          });
        }
        for (const id of ['grupos', 'puntos', 'peligro-area', 'peligro-centro']) {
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
    peligro.current = geojsonPeligro(zonas);
    mapa.current?.getSource('peligro')?.setData(peligro.current);
  }, [zonas]);

  useEffect(() => {
    const m = mapa.current; if (!listo || !m) return;
    for (const id of ['grupos', 'puntos', 'halo', 'calor']) {
      m.setLayoutProperty(id, 'visibility', verFocos && (modo === 'calor' ? id === 'calor' : id !== 'calor') ? 'visible' : 'none');
    }
    for (const id of ['peligro-area', 'peligro-borde', 'peligro-centro']) m.setLayoutProperty(id, 'visibility', verPeligro ? 'visible' : 'none');
    m.setLayoutProperty('base-satelite', 'visibility', base === 'satelite' ? 'visible' : 'none');
    m.setLayoutProperty('base-calles', 'visibility', base === 'calles' ? 'visible' : 'none');
  }, [modo, base, listo, verFocos, verPeligro]);

  useEffect(() => { popup.current?.remove(); }, [verFocos, verPeligro, modo]);

  const boton = (valor, actual, setter, etiqueta) => <button type="button" disabled={!listo} className={valor === actual ? '' : 'sec'} aria-pressed={valor === actual} onClick={() => { setError(''); setter(valor); }}>{etiqueta}</button>;
  return <div className="mapa-panel" aria-labelledby="titulo-mapa">
    <div className="mapa-encabezado"><h2 id="titulo-mapa">Mapa de vigilancia</h2></div>
    <div className="mapa-barra">
      <div className="mapa-opciones" role="group" aria-label="Capa base">{boton('satelite', base, setBase, 'Satelital')}{boton('calles', base, setBase, 'Calles')}</div>
      {verFocos && <div className="mapa-opciones" role="group" aria-label="Representación de puntos de calor">{boton('puntos', modo, setModo, 'Puntos y grupos')}{boton('calor', modo, setModo, 'Densidad')}</div>}
      <button type="button" className="sec centrar-mapa" disabled={!listo} onClick={() => mapa.current?.fitBounds(PERU, { padding: 32, bearing: 0, pitch: 0 })}>Centrar Perú</button>
    </div>
    <div className="mapa" ref={elemento} aria-label="Mapa de peligro meteorológico y puntos de calor en Perú"/>
    <div className="mapa-resumen">
      {verFocos && <span>{features.length} {features.length === 1 ? 'punto visible' : 'puntos visibles'}</span>}
      {verPeligro && <span>{areas.length} {areas.length === 1 ? 'área prioritaria' : 'áreas prioritarias'}</span>}
      <span>{base === 'satelite' ? 'Mapa base NASA Blue Marble' : 'Mapa base OpenStreetMap'}</span>
    </div>
    {error && <p className="error mapa-error" role="status">{error}</p>}
    {verPeligro && areas.length > 0 && <div className="leyenda" aria-label="Leyenda del peligro meteorológico">
      <b>Peligro meteorológico (FWI)</b>
      {Object.values(NIVELES_PELIGRO).map(({ nombre, color }) => <span key={nombre}><i aria-hidden="true" style={{ background: color, borderRadius: 2 }}/>{nombre}</span>)}
    </div>}
    {verFocos && (modo === 'puntos' ? <div className="leyenda" aria-label="Leyenda de puntos de calor">
      <span><i aria-hidden="true" style={{ background: COLORES.OBSERVADO }}/>Punto de calor SERFOR</span>
      {Object.entries(COLORES).filter(([nivel]) => nivel !== 'OBSERVADO' && contar(nivel) > 0).map(([nivel, color]) => <span key={nivel}><i aria-hidden="true" style={{ background: color }}/>{nivel[0] + nivel.slice(1).toLowerCase().replaceAll('_', ' ')} <b>{contar(nivel)}</b></span>)}
      <span><i aria-hidden="true" style={{ background: COLOR_GRUPO }}/>Grupo (selecciona para ampliar)</span>
    </div> : <div className="leyenda"><span className="escala-calor" aria-hidden="true"><i/><i/><i/><i/></span> De menor a mayor densidad de puntos de calor visibles.</div>)}
  </div>;
}
