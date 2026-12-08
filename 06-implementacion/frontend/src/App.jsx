import React, { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Acceso from './Acceso.jsx';
import Icono, { Marca } from './Icono.jsx';
import { api, json } from './api.js';
import { Fecha, Fuentes, ResumenVigilancia, ayerEnPeru, lugar } from './Vigilancia.jsx';
import { filtrosIniciales, PAGINA, parametros, puntosPorDia, SIN_FILAS, useConsulta } from './vigilancia-ux.js';

const cargarMapa = () => import('./Mapa.jsx');
const Mapa = lazy(cargarMapa);
const Meteorologia = lazy(() => import('./Meteorologia.jsx'));
const meteoLocal = import.meta.env?.VITE_METEO_PUBLICO === '1' &&
  ['127.0.0.1', 'localhost', '[::1]'].includes(window.location.hostname);
const Administracion = lazy(() => import('./Administracion.jsx'));
const SECCIONES = {
  vigilancia: 'Vigilancia', registro: 'Observaciones', alertas: 'Avisos y alertas',
  fuentes: 'Fuentes', administracion: 'Administración',
};
const ICONOS = { vigilancia:'map', registro:'list', alertas:'bell', fuentes:'layers', administracion:'user' };
const ESTADO_FUENTE_BREVE = {
  pendiente:'En espera', actualizando:'Consultando', disponible:'Disponible', error:'Error de consulta',
  deshabilitada:'Desactivada', sin_configurar:'Sin configurar',
};

function seccionInicial() {
  const hash = window.location.hash.slice(1);
  return Object.hasOwn(SECCIONES, hash) ? hash : 'vigilancia';
}

function Filtros({ aplicados, aplicar, alcance, soloMapa }) {
  const [borrador, editar] = useState(aplicados);
  const [error, setError] = useState('');
  useEffect(() => { editar(aplicados); setError(''); }, [aplicados]);
  const campo = (id, valor) => {
    setError('');
    editar(actual => ({...actual, [id]:valor,
      ...(id === 'fuente' && valor === 'FIXTURE_DEMO' && actual.fuente !== valor ? {desde:'',hasta:''} : {})}));
  };
  function enviar(e) {
    e.preventDefault();
    if (borrador.desde && borrador.hasta && borrador.desde > borrador.hasta) {
      setError('La fecha Hasta debe ser igual o posterior a Desde.');
      return;
    }
    aplicar(borrador);
  }
  return <form className="ux-filtros" onSubmit={enviar} aria-label="Filtros de observaciones">
    <label>Fuente<select aria-label="Fuente" value={borrador.fuente} onChange={e=>campo('fuente',e.target.value)}>
      <option value="">Todas las fuentes</option><option value="SERFOR">SERFOR</option>
      <option value="NASA_FIRMS">NASA FIRMS</option><option value="FIXTURE_DEMO">Historial de prueba</option>
    </select></label>
    <label>Desde<input type="date" value={borrador.desde} max={borrador.hasta||undefined} onChange={e=>campo('desde',e.target.value)}/></label>
    <label>Hasta<input type="date" value={borrador.hasta} min={borrador.desde||undefined} onChange={e=>campo('hasta',e.target.value)}/></label>
    <div className="ux-grupo">
      <button type="submit"><Icono nombre="search"/>Aplicar filtros</button>
      <button type="button" className="sec" onClick={()=>{editar({...borrador,desde:'',hasta:''});setError('');}}>Limpiar fechas</button>
    </div>
    {borrador.fuente==='FIXTURE_DEMO' && <p className="nota ux-filtro-nota">Datos sintéticos históricos. Las fechas se limpian al elegir esta fuente.</p>}
    {!soloMapa && <p className="nota ux-filtro-nota">Fechas inclusivas en hora de Perú (UTC−05).</p>}
    {alcance && <p className="nota ux-filtro-nota">Área del mapa aplicada. <button type="button" className="sec" onClick={()=>aplicar({...aplicados,territorio:null})}>Quitar área</button></p>}
    {error && <p role="alert" className="error ux-filtro-nota">{error}</p>}
  </form>;
}

function EstadoLectura({ consulta, esperando, vacio, onRetry }) {
  if (consulta.error) return <p className="error" role="alert">{consulta.error}
    {consulta.datos && ' · Se conserva la última lectura de esta consulta.'}{' '}
    <button type="button" className="sec" onClick={onRetry}>Reintentar</button></p>;
  if (consulta.cargando && !consulta.datos) return <p className="nota estado-carga" role="status">{esperando}</p>;
  if (consulta.datos && !consulta.datos.length && vacio) return <p className="estado-vacio" role="status">{vacio}</p>;
  return null;
}

function FuentesBreves({ fuentes, error, boletinVigente }) {
  if (!fuentes && !error) return null;
  const estados = [
    ['SERFOR', fuentes?.serfor],
    ['NASA FIRMS', fuentes?.nasa],
    ['SENAMHI', fuentes?.peligro],
  ];
  return <div className="ux-fuentes-breve" role="group" aria-label="Estado de fuentes externas">
    <strong>Fuentes</strong>
    {fuentes ? estados.map(([nombre, datos]) => <span key={nombre} data-estado={datos?.estado}>
      {nombre}: {nombre === 'SENAMHI' && !boletinVigente && datos?.estado === 'pendiente'
        ? 'Esperando boletín vigente'
        : nombre === 'SENAMHI' && datos?.estado === 'disponible' && !boletinVigente
          ? 'Sin boletín vigente' : ESTADO_FUENTE_BREVE[datos?.estado] ?? 'Sin estado'}
    </span>) : <span>No se pudo consultar su estado.</span>}
    <a href="#fuentes">Ver detalles</a>
  </div>;
}

function mensajeSinFocos(filtros, fuentes) {
  if (filtros.fuente === 'FIXTURE_DEMO') return 'No hay observaciones de prueba para estos filtros.';
  if (filtros.fuente === 'SERFOR' && fuentes?.serfor?.estado === 'deshabilitada')
    return 'SERFOR está desactivada en esta instancia. Revisa el estado de las fuentes.';
  if (filtros.fuente === 'NASA_FIRMS' && fuentes?.nasa?.estado === 'sin_configurar')
    return 'NASA FIRMS no está configurada en este servidor. Revisa el estado de las fuentes.';
  if (!filtros.fuente && ['deshabilitada', 'sin_configurar'].includes(fuentes?.serfor?.estado)
    && ['deshabilitada', 'sin_configurar'].includes(fuentes?.nasa?.estado))
    return 'No hay fuentes de focos activas en esta instancia. Revisa el estado de las fuentes.';
  if (filtros.fuente === 'SERFOR' && fuentes?.serfor?.estado === 'error')
    return 'La consulta a SERFOR no se completó. Revisa el estado de las fuentes.';
  if (filtros.fuente === 'NASA_FIRMS' && fuentes?.nasa?.estado === 'error')
    return 'La consulta a NASA FIRMS no se completó. Revisa el estado de las fuentes.';
  return 'No se encontraron focos para estos filtros.';
}

function ContextoANP({ anp }) {
  if (!anp || anp.estado==='SIN_DATOS') return <p className="nota">Sin contexto de áreas naturales protegidas para esta evaluación.</p>;
  return <div className="ux-contexto-anp">
    <strong>Áreas naturales protegidas</strong>
    {anp.estado==='COINCIDE' ? <ul>{anp.areas.map(area=><li key={JSON.stringify([area.codigo,area.nombre,area.categoria])}>
      {area.nombre} ({area.codigo}) · {area.categoria} · {area.posicion==='LIMITE' ? 'En el límite' : 'Interior'}
    </li>)}</ul> : <p className="nota">Sin coincidencias en la cobertura consultada.</p>}
    <p className="nota">{anp.fuente} · {anp.alcance}. {anp.fecha_corte ? 'Corte: '+anp.fecha_corte : 'Corte sin fecha publicada'} · Descarga: {anp.fecha_descarga}.</p>
  </div>;
}
function Inspector({ punto, evaluaciones, cargando, error, cerrar, enfocar, detalles, consultarMeteo }) {
  if (!punto) return <p className="nota">Selecciona un foco en el mapa o desde la lista de observaciones.</p>;
  return <div className="ux-inspector-detalle">
    <h3>{lugar(punto) || 'Foco de calor'}</h3>
    <dl>
      <div><dt>Fecha · Perú</dt><dd><Fecha valor={punto.fecha} hora={punto.original?.fecha_precision!=='dia'}/></dd></div>
      <div><dt>Fuente</dt><dd>{punto.fuente}</dd></div>
      <div><dt>Coordenadas</dt><dd>{Number(punto.latitud).toFixed(4)}, {Number(punto.longitud).toFixed(4)}</dd></div>
      <div><dt>Producto</dt><dd>{punto.producto || '—'}</dd></div>
      <div><dt>Confianza del sensor</dt><dd>{punto.confianza ?? 'Sin dato'}</dd></div>
      <div><dt>Potencia radiativa</dt><dd>{punto.frp == null ? 'Sin dato' : `${punto.frp} MW`}</dd></div>
    </dl>
    <p className="nota">{punto.fuente==='FIXTURE_DEMO'
      ? 'Dato sintético del historial de prueba.'
      : 'Anomalía satelital que requiere verificación en campo.'}</p>
    {error ? <p className="nota" role="status">La evaluación no está disponible en este momento.</p>
      : cargando ? <p className="nota" role="status">Consultando evaluaciones…</p>
      : evaluaciones.length ? <ul className="ux-lista ux-evaluaciones-breve">{evaluaciones.map(e=> <li key={e.id}>
        <strong>{e.estado==='NO_EVALUADO' ? 'Sin valoración de riesgo' : `Regla experimental · ${e.nivel ?? 'Sin nivel'}`}</strong>
        <span className="nota">{e.version_regla}{e.punto_registrado===false && ' · Registro del foco pendiente'}</span><ContextoANP anp={e.contexto?.anp}/></li>)}</ul>
      : <p className="nota">Sin evaluaciones registradas para este foco.</p>}
    <div className="ux-grupo">
      {enfocar && <button type="button" className="sec" onClick={enfocar}>Ubicar en el mapa</button>}
      <button type="button" className="sec" onClick={detalles}>Abrir registro</button>
      {consultarMeteo && <button type="button" className="sec" onClick={consultarMeteo}>Consultar meteorología del foco</button>}
      <button type="button" className="sec" onClick={cerrar}>Quitar selección</button>
    </div>
  </div>;
}

export default function App() {
  const [sesion, setSesion] = useState(null);
  const [usuario, setUsuario] = useState('admin');
  const [password, setPassword] = useState('');
  const [errorAcceso, setErrorAcceso] = useState('');
  const [busy, setBusy] = useState(false);
  const [pagina, setPagina] = useState(seccionInicial);
  const [filtros, setFiltros] = useState(filtrosIniciales);
  const [offset, setOffset] = useState(0);
  const [revision, actualizar] = useState(0);
  const [auto, setAuto] = useState(true);
  const [vistaRegistro, setVistaRegistro] = useState('observaciones');
  const [vistaAvisos, setVistaAvisos] = useState('revision');
  const [seleccion, setSeleccion] = useState(null);
  const [enfoque, setEnfoque] = useState(null);
  const [mapaVisitado, visitarMapa] = useState(false);
  const [ubicacion, setUbicacion] = useState(null);
  const meteorologia = useRef(null);
  const elegirMeteo = useCallback((latitud, longitud) => {
    if (!Number.isFinite(latitud) || !Number.isFinite(longitud) || Math.abs(latitud)>90 || Math.abs(longitud)>180) return;
    const punto = {latitud:Number(latitud.toFixed(2)),longitud:Number(longitud.toFixed(2))};
    setUbicacion(actual => actual?.latitud === punto.latitud && actual.longitud === punto.longitud ? actual : punto);
    requestAnimationFrame(()=>meteorologia.current?.focus());
  }, []);
  const [capas, setCapas] = useState({ focos:true, peligro:true, alertas:false });
  const [avisoAccion, setAvisoAccion] = useState('');
  const [, validarVigencia] = useState(0);
  const principal = useRef(null);
  const inspector = useRef(null);
  const descarga = useRef(null);
  const token = sesion?.access_token;
  const admin = sesion?.rol === 'admin';
  const seccion = pagina==='administracion' && !admin ? 'vigilancia' : pagina;

  const refrescar = useCallback(() => actualizar(n => n + 1), []);
  const cerrar = useCallback((mensaje = '') => {
    descarga.current?.abort();
    setSesion(null);
    setPassword('');
    setErrorAcceso(mensaje);
    setSeleccion(null);
    setEnfoque(null);
    setUbicacion(null);
    setFiltros(filtrosIniciales());
    setOffset(0);
    setVistaRegistro('observaciones');
    setVistaAvisos('revision');
    setCapas({focos:true,peligro:true,alertas:false});
    setAuto(true);
    visitarMapa(false);
    setAvisoAccion('');
  }, []);
  const sesionVencida = useCallback(() => cerrar('La sesión terminó. Ingresa de nuevo para continuar.'), [cerrar]);

  useEffect(() => {
    function cambiar() {
      const hash = window.location.hash.slice(1);
      if (hash==='contenido') return;
      setPagina(seccionInicial());
    }
    window.addEventListener('hashchange', cambiar);
    return () => window.removeEventListener('hashchange', cambiar);
  }, []);
  useEffect(() => {
    if (!token) return;
    if (seccion==='vigilancia') visitarMapa(true);
    principal.current?.focus({preventScroll:true});
    document.scrollingElement?.scrollTo({top:0, behavior:'instant'});
  }, [seccion,token]);
  useEffect(() => {
    if (token && !admin && pagina==='administracion') {
      window.history.replaceState(null,'','#vigilancia');
      setPagina('vigilancia');
    }
  }, [token,admin,pagina]);

  const consultaPuntos = seccion==='vigilancia'||seccion==='registro';
  const rutaPuntos = useMemo(() => {
    const query=parametros(filtros);
    query.set('limite',String(PAGINA));
    query.set('offset',String(offset));
    return '/api/puntos-calor?'+query;
  }, [filtros,offset]);
  const puntosApi=useConsulta(consultaPuntos?rutaPuntos:null,token,revision,sesionVencida);
  const puntos = puntosApi.datos ?? SIN_FILAS;
  const buscaAlertas=seccion==='vigilancia'||seccion==='alertas';
  const alertasApi=useConsulta(buscaAlertas?'/api/alertas?limite=100':null,token,revision,sesionVencida);
  const vigilanciaApi=useConsulta(seccion==='vigilancia'||seccion==='fuentes'?'/api/vigilancia':null,token,revision,sesionVencida);
  const venceBoletin = Date.parse(vigilanciaApi.datos?.peligro?.valido_hasta);
  useEffect(()=>{
    const restante=venceBoletin-Date.now();
    if (!(restante>0)) return;
    const timer=setTimeout(()=>validarVigencia(n=>n+1),Math.min(restante+1,2_147_483_647));
    return ()=>clearTimeout(timer);
  },[venceBoletin]);
  const evaluacionesPagina=useMemo(() => {
    if (!puntos.length) return null;
    const q=new URLSearchParams({limite:'500'});
    puntos.forEach(p=>q.append('punto_ids',p.id));
    return '/api/evaluaciones?'+q;
  }, [puntos]);
  const requiereEvaluaciones=(seccion==='registro'&&vistaRegistro==='evaluaciones') ||
    (seccion==='vigilancia'&&puntos.some(p=>p.fuente==='FIXTURE_DEMO'));
  const evaluacionesApi=useConsulta(requiereEvaluaciones?evaluacionesPagina:null,token,revision,sesionVencida);
  const focoEnPagina=puntos.find(p=>p.id===seleccion);
  const usaEvaluacionesPagina=requiereEvaluaciones && focoEnPagina?.fuente==='FIXTURE_DEMO';
  const detalleApi=useConsulta(seccion==='vigilancia'&&seleccion&&!focoEnPagina
    ? '/api/puntos-calor/'+encodeURIComponent(seleccion) : null,token,revision,sesionVencida);
  const evaluacionFoco=useConsulta(seccion==='vigilancia'&&seleccion&&!usaEvaluacionesPagina
    ? '/api/evaluaciones?'+new URLSearchParams({punto_id:seleccion,limite:'20'}) : null,token,revision,sesionVencida);
  const ocupado=puntosApi.cargando||alertasApi.cargando||vigilanciaApi.cargando||evaluacionesApi.cargando||detalleApi.cargando||evaluacionFoco.cargando;
  const [pulso, marcarTiempo]=useState(0);
  useEffect(() => {
    if (!token || !auto || seccion==='administracion' || ocupado) return;
    const reloj = setTimeout(() => {
      if (document.hidden) marcarTiempo(n=>n+1);
      else refrescar();
    },30000);
    return () => clearTimeout(reloj);
  }, [token,auto,seccion,ocupado,pulso,refrescar]);

  const alertas = alertasApi.datos ?? SIN_FILAS;
  const avisos = useMemo(()=>alertas.filter(a=>a.canal==='PANEL'),[alertas]);
  const inicioAvisos=Date.parse(ayerEnPeru()+'T00:00:00-05:00');
  const avisosRecientes = avisos.filter(a=>Date.parse(a.fecha)>=inicioAvisos);
  const peligro = venceBoletin>Date.now()?vigilanciaApi.datos.peligro:null;
  const punto = focoEnPagina ?? detalleApi.datos;
  const dias = useMemo(()=>puntosPorDia(puntos),[puntos]);
  const evaluaciones = evaluacionesApi.datos ?? SIN_FILAS;
  const zona = peligro?.zonas ?? SIN_FILAS;
  const evaluarSeleccion = usaEvaluacionesPagina ? evaluacionesApi : evaluacionFoco;
  const evaluacionesSeleccion = usaEvaluacionesPagina
    ? evaluaciones.filter(e=>e.punto_id===seleccion) : evaluacionFoco.datos??SIN_FILAS;

  const aplicar = useCallback(nuevos => {
    setFiltros(nuevos);
    setOffset(0);
    setSeleccion(null);
    setEnfoque(null);
    setAvisoAccion('');
  },[]);
  const areaMapa = useCallback(territorio=>aplicar({...filtros,territorio}),[aplicar,filtros]);
  function navegar(destino) {
    if (window.location.hash !== '#'+destino) window.location.hash=destino;
    setPagina(destino);
  }
  const seleccionar = useCallback(id => {
    setSeleccion(id);
    requestAnimationFrame(() => inspector.current?.focus({preventScroll:false}));
  }, []);
  function cambiarPagina(nuevo) {
    setOffset(nuevo);
    setSeleccion(null);
    setEnfoque(null);
  }

  async function login(e) {
    e.preventDefault();
    setBusy(true);
    setErrorAcceso('');
    if (pagina === 'vigilancia') cargarMapa().then(mapa=>mapa.prepararMotorMapa()).catch(()=>{});
    try {
      setSesion(await json('/api/auth/login','',{method:'POST',body:JSON.stringify({usuario,password})}));
      setPassword('');
    } catch (error) { setErrorAcceso(error.message); }
    finally { setBusy(false); }
  }

  async function exportar() {
    if (descarga.current) return;
    const controlador = new AbortController();
    descarga.current=controlador;
    setAvisoAccion('');
    try {
      const respuesta=await api('/api/puntos-calor/exportar?'+parametros(filtros),token,{signal:controlador.signal});
      const blob=await respuesta.blob();
      if (controlador.signal.aborted) return;
      const url=URL.createObjectURL(blob);
      const enlace=document.createElement('a');
      enlace.href=url; enlace.download='focos-calor-peru.csv'; enlace.click();
      setTimeout(()=>URL.revokeObjectURL(url),0);
    } catch (error) {
      if (!controlador.signal.aborted) {
        if (error.status===401) sesionVencida();
        else setAvisoAccion(error.message);
      }
    } finally { if (descarga.current===controlador) descarga.current=null; }
  }

  if (!token) return <Acceso {...{usuario,password,setUsuario,setPassword,login,busy}} error={errorAcceso}/>;
  const titulo=seccion==='vigilancia'?'Vigilancia geoespacial':SECCIONES[seccion];
  const filtrosUI = <Filtros aplicados={filtros} aplicar={aplicar} alcance={filtros.territorio} soloMapa={seccion==='vigilancia'}/>;
  const paginacion=<div className="paginacion">
    <span>Página {offset/PAGINA+1}</span>
    <div className="acciones"><button className="sec" disabled={!offset||puntosApi.cargando} onClick={()=>cambiarPagina(Math.max(0,offset-PAGINA))}>Anterior</button>
      <button className="sec" disabled={puntos.length<PAGINA||puntosApi.cargando} onClick={()=>cambiarPagina(offset+PAGINA)}>Siguiente</button></div>
  </div>;
  return <>
    <a className="saltar" href="#contenido">Saltar al contenido</a>
    <header className="cabecera">
      <div className="cabecera-interior">
        <a className="marca-producto" href="#vigilancia"><Marca/><span>Incendios EDA Perú<small>Observatorio territorial</small></span></a>
        <div className="sesion"><span className="sesion-rol">{admin?'Administrador':'Analista'}</span>
          <button className="sec" onClick={()=>cerrar()}>Cerrar sesión</button></div>
      </div>
    </header>
    <div className="product-shell">
      <nav className="navegacion product-nav" aria-label="Navegación principal">
          {Object.entries(SECCIONES).filter(([id])=>id!=='administracion'||admin).map(([id,label])=>
            <a key={id} href={'#'+id} aria-current={id===seccion?'page':undefined}><Icono nombre={ICONOS[id]}/>{label}</a>)}
        </nav>
    <main className="dashboard ux-dashboard" id="contenido" tabIndex={-1} ref={principal}>
      <div className={`encabezado-pagina ux-encabezado ${seccion==='vigilancia'?'encabezado-vigilancia':''}`}>
        <div><h1>{titulo}</h1>{seccion==='vigilancia' && <p>Focos satelitales por verificar y peligro meteorológico en Perú.</p>}</div>
        {seccion!=='administracion' && <div className="acciones-encabezado"><span className="hora-local">Perú <span>UTC−05</span></span>
          <button className="sec" disabled={ocupado} onClick={refrescar}><Icono nombre="refresh"/>Actualizar vista</button></div>}
      </div>
      {avisoAccion && <p className="error" role="alert">{avisoAccion}</p>}
      {(seccion==='vigilancia'||mapaVisitado) && <section id="vigilancia" hidden={seccion!=='vigilancia'} aria-label="Mesa de vigilancia">
        {seccion==='vigilancia' && <dl className="atlas-datos" aria-label="Resumen de la consulta">
          <div data-indicador="focos"><Icono nombre="aim"/><dt>Observaciones en esta página</dt><dd>{puntosApi.datos ? puntos.length : '—'}</dd></div>
          <div data-indicador="avisos"><Icono nombre="bell"/><dt>Avisos recientes de revisión</dt><dd>{alertasApi.datos ? (avisosRecientes.length===100?'100+':avisosRecientes.length) : '—'}</dd></div>
          <div data-indicador="peligro"><Icono nombre="layers"/><dt>Áreas del boletín vigente</dt><dd>{peligro ? zona.length : '—'}</dd></div>
          <div data-indicador="dias"><Icono nombre="activity"/><dt>Días con observaciones en esta página</dt><dd>{puntosApi.datos ? dias.length : '—'}</dd></div>
        </dl>}
        {seccion==='vigilancia'&&<div className="ux-barra-filtros">{filtrosUI}
          <FuentesBreves fuentes={vigilanciaApi.datos?.fuentes} error={vigilanciaApi.error} boletinVigente={Boolean(peligro)}/>
        </div>}
        <div className="ux-mesa">
          <div className="cartografia">
            <Suspense fallback={<div className="mapa-panel mapa-carga" role="status">Preparando mapa…</div>}>
              <Mapa puntos={puntos} zonas={zona} alertas={alertas} evaluaciones={evaluaciones} activo={seccion==='vigilancia'}
                verFocos={capas.focos} verPeligro={capas.peligro} verAlertas={capas.alertas}
                seleccionado={seleccion} enfoque={enfoque} onSeleccion={seleccionar}
                onArea={areaMapa} verDepartamentos={capas.departamentos} ubicacion={ubicacion}
                onMeteo={meteoLocal ? elegirMeteo : undefined}/>
            </Suspense>
            {seccion==='vigilancia'&& <EstadoLectura consulta={puntosApi} esperando="Consultando observaciones…"
              vacio={mensajeSinFocos(filtros, vigilanciaApi.datos?.fuentes)} onRetry={refrescar}/>}
            {seccion==='vigilancia'&& <div className="lectura-mapa" aria-label="Lectura del mapa">
              <div><span className="marca-foco" aria-hidden="true"/><p><strong>Foco satelital.</strong> Requiere verificación en campo.</p></div>
              <div><span className="marca-peligro" aria-hidden="true"/><p><strong>Peligro meteorológico.</strong> Condiciones de propagación.</p></div>
              <div><p><strong>Revisión.</strong> Señales registradas para seguimiento.</p></div>
            </div>}
            {seccion==='vigilancia' && dias.length>0 && <section className="panel-tendencia" aria-labelledby="titulo-tendencia">
              <h2 id="titulo-tendencia"><Icono nombre="activity"/> Observaciones por día</h2>
              <p className="nota">Distribución de esta página según los filtros aplicados.</p>
              <ul className="atlas-serie">{dias.map(([dia,total])=><li key={dia}>
                <time dateTime={dia}>{dia}</time><meter min={0} max={Math.max(...dias.map(([,n])=>n))} value={total} aria-hidden="true"/><b>{total}</b>
              </li>)}</ul>
            </section>}
          </div>
          {seccion==='vigilancia'&&<aside className="panel-consulta ux-riel" aria-label="Controles y contexto del mapa">
            <div className="ux-panel-inspector" ref={inspector} tabIndex={-1}><h2><Icono nombre="aim"/> Inspector</h2>
              {detalleApi.cargando && <p role="status">Consultando el foco…</p>}
              {detalleApi.error && <p className="nota" role="status">{detalleApi.error}</p>}
              <Inspector consultarMeteo={meteoLocal && punto ? ()=>elegirMeteo(punto.latitud,punto.longitud) : null} punto={punto} evaluaciones={evaluacionesSeleccion} cargando={evaluarSeleccion.cargando} error={evaluarSeleccion.error}
                enfocar={punto ? ()=>setEnfoque({latitud:punto.latitud,longitud:punto.longitud}) : null}
                detalles={()=>navegar('registro')} cerrar={()=>{setSeleccion(null);setEnfoque(null);inspector.current?.focus();}}/>
              {puntos.length>0&&<details className="ux-indice"><summary>Seleccionar desde la lista ({puntos.length})</summary>
                <ul className="ux-lista">{puntos.map(p=><li key={p.id}><button type="button" className="sec" aria-pressed={p.id===seleccion}
                  onClick={()=>seleccionar(p.id)}>{lugar(p)||`${p.latitud}, ${p.longitud}`} · <Fecha valor={p.fecha} hora={false}/></button></li>)}</ul></details>}
            </div>
            <div className="panel-capas"><h2><Icono nombre="layers"/> Capas temáticas</h2><div className="controles-capas" role="group" aria-label="Capas temáticas">
              {Object.entries({focos:'Focos satelitales',peligro:'Peligro meteorológico',alertas:'Avisos y alertas (últimos 100)',departamentos:'Límites departamentales'}).map(([id,label])=>
                <button type="button" key={id} className="boton-capa" aria-pressed={capas[id]} onClick={()=>setCapas({...capas,[id]:!capas[id]})}>{label}</button>)}
            </div></div>
            {meteoLocal && <section className="panel-capas panel-meteo" aria-labelledby="titulo-meteo" ref={meteorologia} tabIndex={-1}>
              <h2 id="titulo-meteo"><Icono nombre="weather"/> Meteorología</h2>
              {ubicacion ? <>
                <Suspense fallback={<p role="status">Preparando meteorología…</p>}>
                  <Meteorologia key={`${ubicacion.latitud},${ubicacion.longitud}`} ubicacion={ubicacion}/>
                </Suspense>
                <button className="sec meteo-cerrar" type="button" onClick={()=>{setUbicacion(null);meteorologia.current?.focus();}}>Cerrar consulta meteorológica</button>
              </> : <p className="nota">Selecciona una ubicación con los controles del mapa para consultar Open-Meteo.</p>}
            </section>}
            <EstadoLectura consulta={vigilanciaApi} esperando="Consultando fuentes…" onRetry={refrescar}/>
            <EstadoLectura consulta={alertasApi} esperando="Consultando avisos…" onRetry={refrescar}/>
            <ResumenVigilancia peligro={peligro} estado={vigilanciaApi.datos?.fuentes?.peligro?.estado} totalAvisos={avisosRecientes.length}
              avisosDisponibles={Boolean(alertasApi.datos)}/>
            <div className="sync ux-panel-inspector"><label><input type="checkbox" checked={auto} onChange={e=>setAuto(e.target.checked)}/> Refrescar vista cada 30 s</label>
              <p>{puntosApi.leido ? <>Última lectura <Fecha valor={puntosApi.leido}/></> : 'Sin lecturas completadas'}</p></div>
          </aside>}
        </div>
      </section>}
      {seccion==='registro'&&<section id="registro" className="ux-seccion" aria-label="Registro de observaciones">
        {filtrosUI}
        <div className="ux-grupo">
          <button className="sec" aria-pressed={vistaRegistro==='observaciones'} onClick={()=>setVistaRegistro('observaciones')}>Registro de focos</button>
          <button className="sec" aria-pressed={vistaRegistro==='evaluaciones'} onClick={()=>setVistaRegistro('evaluaciones')}>Evaluaciones experimentales</button>
          <button className="sec" onClick={exportar}><Icono nombre="download"/>Exportar CSV para Excel</button>
        </div>
        <EstadoLectura consulta={puntosApi} esperando="Consultando observaciones…" vacio="No se encontraron focos para estos filtros." onRetry={refrescar}/>
        {vistaRegistro==='observaciones'&& <>
          {puntos.length>0 && <div className="tabla" role="region" aria-label="Observaciones de la página" tabIndex={0}><table>
            <thead><tr><th scope="col">Fecha · Perú</th><th scope="col">Ubicación</th><th scope="col">Latitud</th><th scope="col">Longitud</th><th scope="col">Fuente</th><th scope="col">Acción</th></tr></thead>
            <tbody>{puntos.map(p=><tr key={p.id} data-seleccion={p.id===seleccion?true:undefined}><td><Fecha valor={p.fecha} hora={p.original?.fecha_precision!=='dia'}/></td>
              <td>{lugar(p)||'—'}</td><td>{p.latitud}</td><td>{p.longitud}</td><td>{p.fuente}</td>
              <td><button className="sec" aria-label={`Ver foco en mapa · ${lugar(p)||p.id}`}
                onClick={()=>{setSeleccion(p.id);setEnfoque({latitud:p.latitud,longitud:p.longitud});navegar('vigilancia');}}>Ver en mapa</button></td></tr>)}</tbody>
          </table></div>}
          {dias.length>0&&<details><summary>Observaciones por día en esta página</summary><ul className="atlas-serie">
            {dias.map(([dia,total])=><li key={dia}><span>{dia}</span>
              <meter min={0} max={Math.max(...dias.map(([,n])=>n))} value={total} aria-hidden="true"/>
              <span>{total} {total===1?'observación':'observaciones'}</span></li>)}
          </ul></details>}
        </>}
        {vistaRegistro==='evaluaciones' && <>
          <p className="nota">Resultados de reglas experimentales para los focos de esta página.</p>
          <EstadoLectura consulta={evaluacionesApi} esperando="Consultando evaluaciones…" vacio="Sin evaluaciones registradas para esta página." onRetry={refrescar}/>
          {evaluaciones.length>0&&<div className="tabla" role="region" aria-label="Evaluaciones de la página" tabIndex={0}><table>
            <thead><tr><th scope="col">Fecha · Perú</th><th scope="col">Ubicación o foco</th><th scope="col">Resultado</th><th scope="col">Regla</th></tr></thead>
            <tbody>{evaluaciones.map(e=><tr key={e.id}><td><Fecha valor={e.fecha}/></td><td>{lugar(puntos.find(p=>p.id===e.punto_id))||e.punto_id}</td>
              <td>{e.estado==='NO_EVALUADO'?'Sin valoración':e.nivel??'Sin nivel'}{e.punto_registrado===false && ' · Foco pendiente'}</td>
              <td>{e.version_regla}</td></tr>)}</tbody>
          </table></div>}
          {evaluaciones.length===500 && <p className="nota">Se muestran como máximo 500 evaluaciones para esta página.</p>}
        </>}
        {paginacion}
      </section>}
      {seccion==='alertas'&&<section id="alertas" className="ux-seccion" aria-label="Avisos y alertas disponibles">
        <div className="ux-grupo">
          <button className="sec" aria-pressed={vistaAvisos==='revision'} onClick={()=>setVistaAvisos('revision')}>Avisos de revisión</button>
          <button className="sec" aria-pressed={vistaAvisos==='simuladas'} onClick={()=>setVistaAvisos('simuladas')}>Alertas simuladas</button>
        </div>
        <p className="nota">Consulta de los 100 registros más recientes. Los avisos indican focos por verificar.</p>
        <EstadoLectura consulta={alertasApi} esperando="Consultando avisos y alertas…" onRetry={refrescar}/>
        {alertasApi.datos && (()=> {
          const filas=vistaAvisos==='revision'?avisos:alertas.filter(a=>a.canal==='SIMULADO');
          return filas.length?<ul className="lista-avisos">{filas.map(a=><li key={a.id}>
            <div><strong>{a.fuente||'Alerta experimental'}</strong><p className="nota"><Fecha valor={a.fecha}/> · {a.latitud}, {a.longitud}</p>
              <p className="nota">{a.advertencia}</p></div>
            <button type="button" className="sec" onClick={()=>{
              setSeleccion(a.punto_id);setEnfoque({latitud:a.latitud,longitud:a.longitud});navegar('vigilancia');
            }}>Ver en mapa</button></li>)}</ul>:<p className="estado-vacio" role="status">No hay {vistaAvisos==='revision'?'avisos para mostrar':'alertas simuladas para mostrar'}.</p>;
        })()}
      </section>}
      {seccion==='fuentes'&&<section id="fuentes" className="ux-seccion" aria-label="Estado de fuentes externas">
        <EstadoLectura consulta={vigilanciaApi} esperando="Consultando fuentes externas…" onRetry={refrescar}/>
        {vigilanciaApi.datos&&<><Fuentes fuentes={vigilanciaApi.datos.fuentes} boletinVigente={Boolean(peligro)}/>
          <ResumenVigilancia peligro={peligro} estado={vigilanciaApi.datos.fuentes?.peligro?.estado} resumenSolo/></>}
      </section>}
      {seccion==='administracion'&& <section id="administracion" aria-label="Herramientas de administración">
        <Suspense fallback={<p role="status">Preparando administración…</p>}>
          <Administracion token={token} usuario={usuario} sesionVencida={sesionVencida}/>
        </Suspense>
      </section>}
    </main>
    </div>
  </>;
}
