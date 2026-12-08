import React, { memo, useEffect, useMemo, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import contorno from './assets/peru-contexto.json';
import departamentos from './assets/peru-departamentos.geojson?url';
import { TIEMPO, fuenteTemporal } from './cartografia-tiempo.js';
import { cajaConsulta, SIN_FILAS } from './vigilancia-ux.js';
import Icono from './Icono.jsx';
import BusquedaTerritorial from './BusquedaTerritorial.jsx';
import { CAPAS_URBANAS, MAPTILER_DISPONIBLE, finPausaCuota, fuenteUrbana } from './cartografia-urbana.js';
import { BASES, RASTER, fuenteDelError } from './capas-base.js';

maplibregl.setWorkerUrl(workerUrl);

export function prepararMotorMapa() {
  maplibregl.prewarm?.();
}

import { PERU, VACIO, COLORES, NIVELES_PELIGRO, geojson, geojsonPeligro } from './map-data.js';

const COLOR_GRUPO = '#3e7059';
const TEXTOS_MAPA = {
  'Map.Title':'Mapa',
  'AttributionControl.ToggleAttribution':'Ver atribuciones',
  'AttributionControl.MapFeedback':'Informar de un problema cartográfico',
  'FullscreenControl.Enter':'Abrir pantalla completa',
  'FullscreenControl.Exit':'Salir de pantalla completa',
  'NavigationControl.ResetBearing':'Restablecer orientación al norte',
  'NavigationControl.ZoomIn':'Acercar',
  'NavigationControl.ZoomOut':'Alejar',
  'Popup.Close':'Cerrar ventana del mapa',
};
const reticula = {
  type:'MultiLineString',
  coordinates:[
    ...[-90,-87,-84,-81,-78,-75,-72,-69,-66,-63,-60].map(lon=>[[lon,-30],[lon,12]]),
    ...[-27,-24,-21,-18,-15,-12,-9,-6,-3,0,3,6,9].map(lat=>[[-95,lat],[-58,lat]]),
  ],
};

const BASE = {
  version: 8,
  sources: {
    ...RASTER,
    local: { type:'geojson', data:contorno, attribution:'<a href="https://www.naturalearthdata.com/about/terms-of-use/">Natural Earth</a>' },
    reticula: {type:'geojson',data:reticula}
  },
  layers: [
    { id: 'fondo', type: 'background', paint: { 'background-color': '#0a292c' } },
    { id: 'contexto-pais', type:'fill', source:'local', paint:{'fill-color':'#174538'} },
    { id: 'contexto-reticula', type:'line', source:'reticula', paint:{'line-color':'#65988a','line-opacity':.32,'line-width':1} },
    ...Object.keys(RASTER).map(id => ({
      id: 'base-' + id, type:'raster', source:id,
      ...(id === 'landsat' ? {minzoom:8} : {}),
      layout:{visibility:'none'}, paint:{'raster-fade-duration':0},
    })),
    { id: 'contexto-contorno', type:'line', source:'local', paint:{
      'line-color':'#b2d68b', 'line-width':1.5,
      'line-opacity':['interpolate',['linear'],['zoom'],7,.92,11,.35,13,0],
    } },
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
  return p.fuente === 'FIXTURE_DEMO'
    ? detalle('Observación de prueba', campos, 'Dato sintético del historial de prueba.')
    : detalle('Punto de calor', campos, 'Anomalía térmica que requiere verificación en campo.');
}

function detallePeligro({ properties: zona }) {
  const campos = [['Área', zona.nombre], ['Peligro', zona.nivel], ['Fuente', 'SENAMHI']];
  if (zona.rango) campos.push(['Rango percentil FWI', zona.rango]);
  if (zona.valor !== '') campos.push(['Índice FWI', zona.valor]);
  return detalle('Peligro meteorológico de incendio', campos,
    'Condiciones que favorecen la propagación de incendios. Producto experimental de SENAMHI.');
}

function Mapa({ puntos, evaluaciones= SIN_FILAS, zonas, alertas=SIN_FILAS, verFocos = true, verPeligro = true,
  verAlertas=false, activo=true, seleccionado, enfoque, onSeleccion, onArea, verDepartamentos=false, ubicacion, onMeteo }) {
  const elemento = useRef(null), mapa = useRef(null);
  const popup = useRef(null);
  const seleccionar = useRef(onSeleccion);
  const peticiones = useRef(new Map());
  const peticionUrbana = useRef(null);
  const urbanaActiva = useRef(null);
  const metadatosUrbanos = useRef(new Map());
  const pausaCuota = useRef(0);
  const [cuotaHasta, setCuotaHasta] = useState(0);
  function registrarCuota(hasta) {
    pausaCuota.current=Math.max(pausaCuota.current,hasta);
    setCuotaHasta(pausaCuota.current);
  }
  const [urbana, setUrbana] = useState(null);
  const [teselasPendientes, marcarTeselas] = useState(false);
  const [destino, setDestino] = useState(null);
  const modoMeteo = useRef(false);
  const [elegirPunto, setElegirPunto] = useState(false);
  const [temporales, setTemporales] = useState({});
  function detenerTemporal(id) {
    const m = mapa.current;
    if (m?.getLayer(id)) m.removeLayer(id);
    if (m?.getSource(id)) m.removeSource(id);
  }
  const [modo, setModo] = useState('agrupados');
  const [base, setBase] = useState('satelite');
  const baseActual = useRef(base);
  const [zoom, setZoom] = useState(null);
  const [listo, setListo] = useState(false), [error, setError] = useState('');
  const [fallosBase, setFallosBase] = useState({});
  const datos = useMemo(()=>geojson(puntos,evaluaciones),[puntos,evaluaciones]);
  const peligro = useMemo(()=>geojsonPeligro(zonas),[zonas]);
  const revision = useMemo(()=>({
    type:'FeatureCollection',features:alertas.filter(a=>Number.isFinite(a.latitud)&&Number.isFinite(a.longitud)
      &&Math.abs(a.latitud)<=90&&Math.abs(a.longitud)<=180).map(a=>({
      type:'Feature',geometry:{type:'Point',coordinates:[a.longitud,a.latitud]},
      properties:{id:a.punto_id,canal:a.canal,advertencia:a.advertencia},
    })),
  }),[alertas]);
  const {features}=datos, areas=peligro.features;
  const esUrbana=Object.hasOwn(CAPAS_URBANAS,base);
  const fuentes = base === 'satelite' ? ['satelite', 'landsat'] : base==='blue' ? ['satelite'] : [base];
  const activas = fuentes.filter(id => !fallosBase[id] && id !== 'local');
  const alertasBase = fuentes.filter(id => fallosBase[id]);
  const baseVisible = (esUrbana && urbana?.modo!==base) || !activas.length || (base === 'satelite' && fallosBase.satelite && zoom < 8) ? 'local' : base;
  const contar = nivel => features.filter(f => f.properties.nivel === nivel).length;

  useEffect(()=>{seleccionar.current=onSeleccion;},[onSeleccion]);

  useEffect(() => {
    let m, resize;
    try {
      m = new maplibregl.Map({ container: elemento.current, style: BASE, locale: TEXTOS_MAPA,
        bounds: PERU, fitBoundsOptions: { padding: 32 }, maxZoom: 22, minZoom: 2, renderWorldCopies: false });
      mapa.current = m;
      m.addControl(new maplibregl.NavigationControl(), 'top-right');
      m.addControl(new maplibregl.FullscreenControl(), 'top-right');
      m.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
      if (typeof ResizeObserver !== 'undefined') { resize = new ResizeObserver(() => m.resize()); resize.observe(elemento.current); }
      m.on('error', e => {
        // MapLibre cancela teselas pendientes al desplazar la cámara.
        if (e?.error?.name === 'AbortError') return;
        if (e.sourceId && Object.hasOwn(TIEMPO,e.sourceId)) {
          detenerTemporal(e.sourceId);
          setTemporales(actual=>({...actual,[e.sourceId]:{error:e.error?.status ? 'HTTP ' + e.error.status : 'teselas no disponibles'}}));
          return;
        }
        if (e.sourceId === 'departamentos') {
          setError('Los límites departamentales no se pudieron cargar. El contorno nacional sigue disponible.');
          return;
        }
        if (e.sourceId && Object.hasOwn(CAPAS_URBANAS,e.sourceId)) {
          if (e.sourceId===baseActual.current) {
            const codigo=e.error?.status;
            if (codigo===429 && pausaCuota.current<=Date.now()) registrarCuota(finPausaCuota());
            setFallosBase(actual=>actual[e.sourceId]?actual:{...actual,[e.sourceId]:codigo || 'red'});
          }
          return;
        }
        const fuente = fuenteDelError(e ?? {});
        if (fuente) {
          if (fuente === baseActual.current || (baseActual.current === 'satelite' && fuente === 'landsat') || (baseActual.current === 'blue' && fuente === 'satelite')) {
            setFallosBase(anteriores => anteriores[fuente] ? anteriores : {
              ...anteriores, [fuente]: e.error?.status || 'red',
            });
          }
          return;
        }
        setError('El mapa encontró un problema de renderizado. Las observaciones y avisos siguen disponibles en sus listas.');
      });
      const leerZoom = () => setZoom(m.getZoom?.() ?? null);
      m.on('zoomend', leerZoom);
      m.on('sourcedataloading',e=>{
        if (urbanaActiva.current && e.sourceId===urbanaActiva.current) marcarTeselas(true);
      });
      m.on('idle',()=>{if(urbanaActiva.current)marcarTeselas(false);});
      m.on('load', () => {
        leerZoom();
        m.addSource('peligro', { type: 'geojson', data: VACIO });
        m.addSource('ubicacion-meteo', {type:'geojson', data:VACIO});
        m.addSource('destino-busqueda', {type:'geojson',data:VACIO});
        m.addSource('observaciones', { type: 'geojson', data: VACIO, cluster: true, clusterRadius: 45, clusterMaxZoom: 10 });
        m.addSource('densidad', { type: 'geojson', data: VACIO });
        m.addSource('revision', {type:'geojson',data:VACIO});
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
          'circle-color': ['get', 'color'], 'circle-radius': 13, 'circle-opacity': .2, 'circle-blur': .22 } });
        m.addLayer({ id: 'grupos', type: 'circle', source: 'observaciones', filter: ['has', 'point_count'], paint: {
          'circle-color': COLOR_GRUPO, 'circle-radius': ['step', ['get', 'point_count'], 16, 10, 23, 50, 31],
          'circle-opacity': .92, 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
        m.addLayer({ id: 'puntos', type: 'circle', source: 'observaciones', filter: ['!', ['has', 'point_count']], paint: {
          'circle-color': ['get', 'color'], 'circle-radius': 6, 'circle-stroke-color': '#20332a', 'circle-stroke-width': 1.8 } });
        m.addLayer({ id:'seleccion', type:'circle',source:'densidad',filter:['==',['get','id'],''],
          paint:{'circle-radius':12,'circle-color':'transparent','circle-stroke-color':'#f6bd70','circle-stroke-width':2.1} });
        m.addLayer({id:'revision',type:'circle',source:'revision',layout:{visibility:'none'},paint:{
          'circle-radius':10,'circle-color':'transparent','circle-stroke-width':2.2,
          'circle-stroke-color':['match',['get','canal'],'SIMULADO','#d8c7f4','#f0f1b4'],
        }});
        m.addLayer({id:'ubicacion-meteo',type:'circle',source:'ubicacion-meteo',paint:{
          'circle-radius':8,'circle-color':'#aeefd0','circle-stroke-width':2,'circle-stroke-color':'#0b291e',
        }});
        m.addLayer({id:'destino-busqueda',type:'circle',source:'destino-busqueda',paint:{
          'circle-radius':8,'circle-color':'#d1f5a6','circle-stroke-width':2,'circle-stroke-color':'#11291e',
        }});
        m.on('click', 'grupos', async e => {
          const f = e.features?.[0]; if (!f || modoMeteo.current) return;
          try { const z = await m.getSource('observaciones').getClusterExpansionZoom(f.properties.cluster_id);
            if (mapa.current === m) m.easeTo({ center: f.geometry.coordinates, zoom: z, duration:0 }); } catch { /* fuente actualizada */ }
        });
        m.on('click', 'puntos', e => {
          const f = e.features?.[0]; if (!f || modoMeteo.current) return;
          if (seleccionar.current) seleccionar.current(f.properties.id);
          else mostrarDetalle(f.geometry.coordinates, detallePunto(f));
        });
        m.on('click','revision',e=>{
          const f=e.features?.[0];
          if (!modoMeteo.current && f && seleccionar.current && !m.queryRenderedFeatures(e.point,{layers:['puntos','grupos']}).length) seleccionar.current(f.properties.id);
        });
        const mostrarDetalle = (coordenadas, contenido) => {
          popup.current?.remove();
          popup.current = new maplibregl.Popup({ offset: 12, maxWidth: '300px' })
            .setLngLat(coordenadas).setDOMContent(contenido).addTo(m);
        };
        for (const id of ['peligro-area', 'peligro-centro']) {
          m.on('click', id, e => {
            const f = e.features?.[0];
            if (modoMeteo.current || !f || m.queryRenderedFeatures(e.point, { layers: ['grupos', 'puntos','revision'] }).length) return;
            mostrarDetalle(e.lngLat, detallePeligro(f));
          });
        }
        for (const id of ['grupos', 'puntos', 'peligro-area', 'peligro-centro','revision']) {
          m.on('mouseenter', id, () => { m.getCanvas().style.cursor = 'pointer'; });
          m.on('mouseleave', id, () => { m.getCanvas().style.cursor = ''; });
        }
        m.on('click', e=>{
          if (!modoMeteo.current) return;
          modoMeteo.current=false;
          setElegirPunto(false);
          const sitio=e.lngLat.wrap();
          onMeteo?.(sitio.lat,sitio.lng);
        });
        setListo(true);
      });
    } catch { setError('MapLibre no pudo iniciarse. Comprueba WebGL en tu navegador.'); }
    return () => {
      for (const controller of peticiones.current.values()) controller.abort();
      peticiones.current.clear();
      peticionUrbana.current?.abort();
      resize?.disconnect();
      popup.current?.remove();
      mapa.current = null;
      m?.remove();
    };
  }, []);

  useEffect(() => {
    if (!listo || !activo) return;
    for (const id of ['observaciones', 'densidad']) mapa.current?.getSource(id)?.setData(datos);
  }, [activo,datos,listo]);

  useEffect(() => {
    if (listo && activo) mapa.current?.getSource('peligro')?.setData(peligro);
  }, [activo,peligro,listo]);

  useEffect(()=>{
    if (listo && activo && verAlertas) mapa.current?.getSource('revision')?.setData(revision);
  },[activo,listo,revision,verAlertas]);
  useEffect(()=>{
    if (!listo || !activo || !enfoque) return;
    mapa.current?.easeTo({center:[enfoque.longitud,enfoque.latitud],zoom:Math.max(mapa.current.getZoom(),8),duration:0});
  },[activo,enfoque,listo]);
  useEffect(()=>{
    if (listo&&activo) mapa.current?.setFilter('seleccion',['==',['get','id'],seleccionado ?? '']);
  },[activo,listo,seleccionado]);
  useEffect(()=>{
    if (!listo || modo==='calor') return;
    mapa.current?.getSource('observaciones')?.setClusterOptions({cluster:modo==='agrupados'});
  },[modo,listo]);
  useEffect(() => {
    const m = mapa.current; if (!listo || !m) return;
    for (const id of ['grupos', 'puntos', 'halo', 'calor']) {
      m.setLayoutProperty(id, 'visibility', verFocos && (modo === 'calor' ? id === 'calor' : id !== 'calor') ? 'visible' : 'none');
    }
    for (const id of ['peligro-area', 'peligro-borde', 'peligro-centro']) m.setLayoutProperty(id, 'visibility', verPeligro ? 'visible' : 'none');
    m.setLayoutProperty('seleccion','visibility',verFocos?'visible':'none');
    m.setLayoutProperty('revision','visibility',verAlertas?'visible':'none');
  }, [modo, listo, verAlertas, verFocos, verPeligro]);

  useEffect(() => {
    const m = mapa.current;
    if (!listo || !m) return;
    for (const id of Object.keys(RASTER)) {
      const seleccionada = id === base || (base === 'satelite' && id === 'landsat') || (base==='blue' && id==='satelite');
      m.setLayoutProperty('base-' + id, 'visibility', seleccionada && !fallosBase[id] ? 'visible' : 'none');
    }
  }, [base, fallosBase, listo]);

  useEffect(() => { popup.current?.remove(); }, [verFocos, verPeligro, modo]);

  useEffect(()=>{
    if (!listo || !activo) return;
    const m=mapa.current;
    const dato=ubicacion ? {type:'Feature', properties:{},geometry:{type:'Point',coordinates:[ubicacion.longitud,ubicacion.latitud]}} : VACIO;
    m?.getSource('ubicacion-meteo')?.setData(dato);
  },[activo,listo,ubicacion]);

  useEffect(()=>{
    const m=mapa.current;
    if (!listo || !m) return;
    if (verDepartamentos && !m.getLayer('departamentos')) {
      m.addSource('departamentos',{type:'geojson',data:departamentos,
        attribution:'<a href="https://www.geoboundaries.org/" target="_blank" rel="noopener">geoBoundaries PER ADM1 · 2008</a>'});
      m.addLayer({id:'departamentos',type:'line',source:'departamentos',paint:{
        'line-color':'#dcf8be','line-opacity':.74,'line-width':['interpolate',['linear'],['zoom'],4,1,10,2],
      }},'contexto-contorno');
    } else if (m.getLayer?.('departamentos')) {
      m.setLayoutProperty('departamentos','visibility',verDepartamentos?'visible':'none');
    }
  },[listo,verDepartamentos]);

  async function alternarTemporal(id) {
    const m=mapa.current;
    if (temporales[id]?.cargando || temporales[id]?.fecha) {
      peticiones.current.get(id)?.abort();
      peticiones.current.delete(id);
      detenerTemporal(id);
      setTemporales(actual=>({...actual,[id]:null}));
      return;
    }
    const controller=new AbortController();
    const temporizador=setTimeout(()=>controller.abort(),7_000);
    peticiones.current.set(id,controller);
    setTemporales(actual=>({...actual,[id]:{cargando:true}}));
    try {
      const {fecha,fuente}=await fuenteTemporal(id,controller.signal);
      if (peticiones.current.get(id)!==controller) return;
      m.addSource(id,fuente);
      m.addLayer({id,source:id,type:'raster',paint:{'raster-opacity':id==='lluvia'?.66:1}},
        id==='viirs' && m.getLayer('lluvia') ? 'lluvia' : 'contexto-contorno');
      setTemporales(actual=>({...actual,[id]:{fecha}}));
    } catch (error) {
      if (peticiones.current.get(id) === controller) setTemporales(actual=>({...actual,[id]:{
        error:controller.signal.aborted?'tiempo de espera agotado':error.message,
      }}));
    } finally {
      clearTimeout(temporizador);
      if (peticiones.current.get(id)===controller) peticiones.current.delete(id);
    }
  }

  function alternarMeteo() {
    modoMeteo.current=!modoMeteo.current;
    setElegirPunto(modoMeteo.current);
  }

  function desplazarBusqueda(lugar) {
    const m=mapa.current;
    m?.jumpTo({center:[lugar.longitud,lugar.latitud],zoom:15});
    m?.getSource('destino-busqueda')?.setData({type:'Feature',properties:{},
      geometry:{type:'Point',coordinates:[lugar.longitud,lugar.latitud]}});
    setDestino(lugar);
  }

  async function elegirBase(valor, reintento=false) {
    const m=mapa.current;
    if (!m || (valor===baseActual.current && !reintento)) return;
    peticionUrbana.current?.abort();
    peticionUrbana.current=null;
    const anterior=urbanaActiva.current;
    if (anterior) {
      m.setLayoutProperty('base-'+anterior,'visibility','none');
      urbanaActiva.current=null;
    }
    baseActual.current=valor;
    setBase(valor);
    setUrbana(null);
    marcarTeselas(false);
    if (!Object.hasOwn(CAPAS_URBANAS,valor)) return;
    if (pausaCuota.current>Date.now()) {
      setFallosBase(actual=>({...actual,[valor]:429}));
      return;
    }
    const controller=new AbortController();
    peticionUrbana.current=controller;
    const tiempo=setTimeout(()=>controller.abort(),7_000);
    setFallosBase(actual=>({...actual,[valor]:null}));
    try {
      const fuente=metadatosUrbanos.current.get(valor) ?? await fuenteUrbana(valor,controller.signal);
      if (peticionUrbana.current!==controller) return;
      if (controller.signal.aborted) throw new Error('Tiempo agotado.');
      metadatosUrbanos.current.set(valor,fuente);
      urbanaActiva.current=valor;
      if (m.getLayer('base-'+valor)) {
        if (reintento) m.getSource(valor)?.setTiles(fuente.tiles);
        m.setLayoutProperty('base-'+valor,'visibility','visible');
      } else {
        m.addSource(valor,fuente);
        m.addLayer({id:'base-'+valor,type:'raster',source:valor,paint:{'raster-fade-duration':0}},
          m.getLayer('viirs') ? 'viirs' : m.getLayer('lluvia') ? 'lluvia' : 'contexto-contorno');
      }
      setUrbana({modo:valor,maxzoom:fuente.maxzoom});
    } catch(error) {
      if (peticionUrbana.current===controller) {
        const codigo=error.status;
        if (codigo===429) registrarCuota(error.pausaHasta ?? finPausaCuota());
        setFallosBase(actual=>({...actual,[valor]:codigo||'red'}));
      }
    } finally {
      clearTimeout(tiempo);
      if (peticionUrbana.current===controller) peticionUrbana.current=null;
    }
  }

  useEffect(()=>{
    if (urbana?.modo===base && mapa.current?.getLayer('base-'+base)) {
      mapa.current.setLayoutProperty('base-'+base,'visibility',fallosBase[base]?'none':'visible');
    }
  },[base,fallosBase,urbana]);

  function reintentarBase() {
    if (esUrbana) {
      elegirBase(base,true);
      return;
    }
    for (const id of alertasBase) mapa.current?.getSource(id)?.setTiles(RASTER[id].tiles);
    setFallosBase(actual => Object.fromEntries(Object.entries(actual).filter(([id]) => !alertasBase.includes(id))));
  }

  const niveles=[12,14,16,17,18,...[19,20,21,22].filter(n=>n<=(urbana?.maxzoom??18))];
  const boton = (valor, actual, setter, etiqueta) => <button type="button" disabled={!listo} className={valor === actual ? '' : 'sec'} aria-pressed={valor === actual} onClick={() => setter(valor)}>{etiqueta}</button>;
  return <div className="mapa-panel" aria-labelledby="titulo-mapa">
    <div className="mapa-encabezado"><h2 id="titulo-mapa"><Icono nombre="map"/> Mapa de vigilancia</h2>
      {zoom !== null && <span className="mapa-zoom">ZOOM {zoom.toFixed(1)}</span>}</div>
    <BusquedaTerritorial lista={listo} onSeleccionar={desplazarBusqueda}
      foco={()=>elemento.current?.querySelector('canvas')?.focus()}/>
    <div className="mapa-barra mapa-controles-principales">
      <div className="mapa-opciones mapa-bases" role="group" aria-label="Mapa base">{MAPTILER_DISPONIBLE && <>
        {boton('urbano', base, elegirBase, 'Satélite urbano')}{boton('hibrido', base, elegirBase, 'Híbrido urbano')}
      </>}{boton('satelite', base, elegirBase, 'Landsat histórico')}{boton('blue', base, elegirBase, 'Blue Marble')}{boton('calles', base, elegirBase, 'Calles')}{boton('relieve', base, elegirBase, 'Relieve')}{boton('local', base, elegirBase, 'Contorno local')}</div>
      {verFocos && <div className="mapa-opciones" role="group" aria-label="Representación de puntos de calor">{boton('agrupados', modo, setModo, 'Agrupados')}{boton('puntos', modo, setModo, 'Puntos')}{boton('calor', modo, setModo, 'Densidad')}</div>}
      <button type="button" className="sec centrar-mapa" disabled={!listo} onClick={() => mapa.current?.fitBounds(PERU, { padding: 32, bearing: 0, pitch: 0, duration:180 })}><Icono nombre="aim"/>Centrar Perú</button>
      <label className="mapa-salto-nivel">Zoom
        <select aria-label="Ir a nivel de zoom" disabled={!listo} value={niveles.includes(zoom)?zoom:''}
          onChange={e=>{if (e.target.value) mapa.current?.setZoom(Number(e.target.value));}}>
          <option value="">Nivel</option>{niveles.map(n=><option key={n} value={n}>{n}</option>)}
        </select>
      </label>
      {onArea && <button type="button" className="sec" disabled={!listo} onClick={()=>{
        const caja=cajaConsulta(mapa.current.getBounds());
        if(caja) onArea(caja);
        else setError('No se pudo calcular el área de consulta. Centra Perú y vuelve a intentarlo.');
      }}><Icono nombre="search"/>Buscar en esta área</button>}
    </div>
    <div className="mapa-meteo" role="group" aria-label="Herramientas ambientales del mapa">
      {onMeteo && <>
        <button type="button" className="sec" disabled={!listo} onClick={()=>{
          const centro=mapa.current?.getCenter()?.wrap();
          if(centro){modoMeteo.current=false;setElegirPunto(false);onMeteo(centro.lat,centro.lng);}
        }}>Meteorología del centro</button>
        <button type="button" className="sec" disabled={!listo} aria-pressed={elegirPunto} onClick={alternarMeteo}>Elegir punto meteorológico</button>
      </>}
      {Object.entries(TIEMPO).map(([id,{titulo}])=><button type="button" key={id} className="sec" disabled={!listo}
        aria-pressed={Boolean(temporales[id]?.fecha||temporales[id]?.cargando)} onClick={()=>alternarTemporal(id)}>{titulo}</button>)}
    </div>
    {elegirPunto && <p className="nota mapa-credito" role="status">Pulsa un punto del mapa. Con el teclado, desplaza el mapa y usa Meteorología del centro.</p>}
    {!MAPTILER_DISPONIBLE && <p className="nota mapa-credito">Satélite urbano e híbrido requieren una clave de MapTiler para este origen.</p>}
    <div className="mapa-visor">
    <div className={elegirPunto?'mapa mapa-meteo-en-eleccion':'mapa'} ref={elemento} aria-label="Mapa de peligro meteorológico y puntos de calor en Perú"/>
    {esUrbana && baseVisible===base && <a className="mapa-marca-proveedor" href="https://www.maptiler.com/" target="_blank" rel="noopener">
      <img src="https://api.maptiler.com/resources/logo.svg" alt="MapTiler"/>
    </a>}
    </div>
    <div className="mapa-resumen">
      {verFocos && <span>{features.length} {features.length === 1 ? 'punto de la consulta' : 'puntos de la consulta'}</span>}
      {verPeligro && <span>{areas.length} {areas.length === 1 ? 'área prioritaria' : 'áreas prioritarias'}</span>}
      {verAlertas && <span>{revision.features.length} avisos y alertas cartografiables</span>}
      <span>Base activa · {BASES[baseVisible]}</span>
      {destino && <span>Ubicación · {destino.etiqueta}</span>}
    </div>
    {esUrbana && (!urbana || teselasPendientes) && !fallosBase[base] && <p className="nota mapa-credito" role="status">Cargando la cartografía urbana…</p>}
    {esUrbana && urbana && !fallosBase[base] && <p className="nota mapa-credito">
      Matriz de teselas del proveedor hasta z{urbana.maxzoom}. El detalle de la imagen depende de la cobertura y la captura original.
      {zoom!==null && Math.round(zoom+1)>urbana.maxzoom && ' Ampliación digital de la última tesela disponible.'}
    </p>}
    {base === 'satelite' && activas.length > 0 && <p className="nota mapa-credito">
      {fallosBase.satelite ? 'Landsat WELD (2000) en el entorno de Perú, desde zoom 8 del visor.' : fallosBase.landsat
        ? 'Blue Marble · resolución nativa hasta z8.' : 'Blue Marble · detalle histórico Landsat WELD (2000) en el entorno de Perú, desde zoom 8 del visor.'}
      {zoom >= (fallosBase.landsat ? 8 : 12) && ' Ampliación de imagen sin detalle adicional.'}
    </p>}
    {base==='blue' && baseVisible==='blue' && <p className="nota mapa-credito">
      Blue Marble · referencia global. Teselas hasta z8.{zoom>=8 && ' Ampliación digital sin detalle adicional.'}
    </p>}
    {alertasBase.length > 0 && <div className="mapa-error error"><p role="status">
      {alertasBase.map(id => id === 'landsat' ? 'Landsat WELD' : id === 'satelite' ? 'Blue Marble' : BASES[id]).join(' y ')} no disponible
      {alertasBase.map(id => fallosBase[id]).filter(Number.isInteger).map(codigo => ` (HTTP ${codigo})`).join('')}.
      {esUrbana && fallosBase[base]===429 && ' Límite de MapTiler. Reintento disponible desde las '+new Date(cuotaHasta).toLocaleTimeString('es-PE',{hour:'2-digit',minute:'2-digit',second:'2-digit',timeZone:'America/Lima'})+' (hora de Perú).'}
      {baseVisible !== 'local' ? ' Se conserva la otra cobertura y el contorno local.' : ' Se muestra el contorno local; las capas temáticas siguen disponibles.'}
    </p><button className="sec" type="button" onClick={reintentarBase}>Reintentar mapa base</button></div>}
    {Object.entries(temporales).map(([id,estado])=>{
      if (!estado) return null;
      const {titulo,tipo,leyenda}=TIEMPO[id];
      return <p key={id} className={estado.error?'error mapa-error':'nota mapa-credito'} role="status">
        <strong>{titulo}.</strong> {estado.error ? ` No disponible: ${estado.error}. Las demás capas siguen activas.` :
          estado.cargando ? ' Buscando la fecha disponible…' : <> <time dateTime={estado.fecha}>{estado.fecha}</time> UTC · {tipo}
            {leyenda && <> <a href={leyenda} target="_blank" rel="noreferrer">Ver escala NASA (mm/h)</a>.</>}</>}
      </p>;
    })}
    {error && <p className="error mapa-error" role="status">{error}</p>}
    {verPeligro && areas.length > 0 && <div className="leyenda" aria-label="Leyenda del peligro meteorológico">
      <b>Peligro meteorológico (FWI)</b>
      {Object.values(NIVELES_PELIGRO).map(({ nombre, color }) => <span key={nombre}><i aria-hidden="true" style={{ background: color, borderRadius: 2 }}/>{nombre}</span>)}
    </div>}
    {verFocos && (modo !== 'calor' ? <div className="leyenda" aria-label="Leyenda de puntos de calor">
      <span><i aria-hidden="true" style={{ background: COLORES.OBSERVADO }}/>Foco satelital</span>
      {Object.entries(COLORES).filter(([nivel]) => nivel !== 'OBSERVADO' && contar(nivel) > 0).map(([nivel, color]) => <span key={nivel}><i aria-hidden="true" style={{ background: color }}/>{nivel[0] + nivel.slice(1).toLowerCase().replaceAll('_', ' ')} <b>{contar(nivel)}</b></span>)}
      {modo==='agrupados'&&<span><i aria-hidden="true" style={{ background: COLOR_GRUPO }}/>Grupo (selecciona para ampliar)</span>}
    </div> : <div className="leyenda"><span className="escala-calor" aria-hidden="true"><i/><i/><i/><i/></span> De menor a mayor densidad de los puntos de calor de la consulta.</div>)}
    {verAlertas&&<div className="leyenda" aria-label="Leyenda de avisos y alertas">
      <span><i style={{border:'2px solid #f3d18c'}} aria-hidden="true"/>Aviso por verificar</span>
      <span><i style={{border:'2px solid #a5b4fc'}} aria-hidden="true"/>Alerta simulada</span></div>}
  </div>;
}

export default memo(Mapa);
