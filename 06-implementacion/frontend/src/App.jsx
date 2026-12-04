import React,{lazy,Suspense,useState,useEffect,useCallback,useRef} from 'react';
import Acceso from './Acceso.jsx';
import {api,json} from './api.js';
import { Avisos, Fecha, Fuentes, ResumenVigilancia, ayerEnPeru, lugar } from './Vigilancia.jsx';

const Mapa=lazy(()=>import('./Mapa.jsx'));

export default function App(){
  const [token,setToken]=useState(''),[rol,setRol]=useState(''),[usuario,setUsuario]=useState('admin'),[password,setPassword]=useState('');
  const [puntos,setPuntos]=useState([]),[evaluaciones,setEvaluaciones]=useState([]),[alertas,setAlertas]=useState([]);
  const [desde,setDesde]=useState(ayerEnPeru),[hasta,setHasta]=useState(''),[fuente,setFuente]=useState('SERFOR'),[offset,setOffset]=useState(0);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [vigilancia,setVigilancia]=useState(null);
  const [usuarios,setUsuarios]=useState([]),[auditoria,setAuditoria]=useState([]),[nuevo,setNuevo]=useState(''),[nuevaClave,setNuevaClave]=useState(''),[nuevoRol,setNuevoRol]=useState('analista');
  const [ultima,setUltima]=useState(null), [auto,setAuto]=useState(true);
  const [verFocos,setVerFocos]=useState(true), [verPeligro,setVerPeligro]=useState(true);
  const secuencia=useRef(0), enCurso=useRef(false);
  const filtro=useCallback(()=>{
    const q=new URLSearchParams({fuente});
    if(desde)q.set('desde',desde+'T00:00:00-05:00');
    if(hasta)q.set('hasta',hasta+'T23:59:59-05:00');
    return q;
  },[desde,hasta,fuente]);
  const cerrar=()=>{
    secuencia.current++;
    enCurso.current=false;
    setBusy(false);setUltima(null);setToken('');setRol('');
    setPuntos([]);setEvaluaciones([]);setAlertas([]);setVigilancia(null);
    setUsuarios([]);setAuditoria([]);setOffset(0);setNuevaClave('');
  };
  const fallo=e=>{setError(e.message);if(e.status===401&&token)cerrar();};
  const actualizar=useCallback(async(silencioso=false)=>{
    const id=++secuencia.current;
    if(!token){enCurso.current=false;return;}
    enCurso.current=true;
    if(silencioso!==true)setBusy(true);setError('');
    try{
      const q=filtro();q.set('limite','100');q.set('offset',String(offset));
      const [p,a,v]=await Promise.all([
        json('/api/puntos-calor?'+q,token),
        json('/api/alertas?limite=100',token),
        json('/api/vigilancia',token).catch(e=>{if(e.status===401)throw e;return null;}),
      ]);
      const eq=new URLSearchParams({limite:'500'});p.forEach(x=>eq.append('punto_ids',x.id));
      const resultados=p.length?await json('/api/evaluaciones?'+eq,token):[];
      if(id!==secuencia.current)return;
      setPuntos(p);setEvaluaciones(resultados);setAlertas(a);setVigilancia(v);setUltima(new Date());
      if(rol==='admin'){
        const [us,au]=await Promise.all([json('/api/admin/usuarios',token),json('/api/admin/auditoria',token)]);
        if(id!==secuencia.current)return;
        setUsuarios(us);setAuditoria(au);
      }
    }catch(e){if(id===secuencia.current){setError(e.message);if(e.status===401){setToken('');setRol('');setUltima(null);}}}finally{if(id===secuencia.current){enCurso.current=false;setBusy(false);}}
  },[token,rol,filtro,offset]);
  useEffect(()=>{actualizar();return ()=>{secuencia.current++;enCurso.current=false;};},[actualizar]);
  useEffect(()=>{if(!token||!auto)return;const timer=setInterval(()=>{if(!enCurso.current&&!document.hidden)actualizar(true);},30000);return ()=>clearInterval(timer);},[token,auto,actualizar]);
  async function login(e){e.preventDefault();setBusy(true);setError('');try{const r=await json('/api/auth/login','',{method:'POST',body:JSON.stringify({usuario,password})});setRol(r.rol);setToken(r.access_token);setPassword('');}catch(e){fallo(e);}finally{setBusy(false);}}
  async function exportar(){try{const r=await api('/api/puntos-calor/exportar?'+filtro(),token);const u=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=u;a.download='puntos-calor.csv';a.click();URL.revokeObjectURL(u);}catch(e){fallo(e);}}
  async function crear(e){e.preventDefault();try{await json('/api/admin/usuarios',token,{method:'POST',body:JSON.stringify({usuario:nuevo,password:nuevaClave,rol:nuevoRol})});setNuevo('');setNuevaClave('');await actualizar();}catch(e){fallo(e);}}
  async function editar(u,rol,activo){try{await json('/api/admin/usuarios/'+encodeURIComponent(u.usuario),token,{method:'PATCH',body:JSON.stringify({rol,activo})});await actualizar();}catch(e){fallo(e);}}
  if (!token) return <Acceso {...{usuario,password,setUsuario,setPassword,login,busy,error}}/>;
  const peligro=Date.parse(vigilancia?.peligro?.valido_hasta)>Date.now()?vigilancia.peligro:null;
  const desdeAvisos=Date.parse(ayerEnPeru()+'T00:00:00-05:00');
  const avisos=alertas.filter(aviso=>aviso.canal==='PANEL'&&Date.parse(aviso.fecha)>=desdeAvisos);
  return <>
  <a className="saltar" href="#contenido">Saltar al panel</a>
  <header className="cabecera">
    <div className="cabecera-interior">
      <a className="marca-producto" href="#observaciones">
        <span className="marca-simbolo" aria-hidden="true"/>
        <span>Incendios EDA Perú</span>
      </a>
      <nav className="navegacion" aria-label="Secciones">
        <a href="#observaciones">Monitoreo</a>
        <a href="#alertas">Avisos</a>
        <a href="#registro">Registro</a>
        {rol==='admin' && <a href="#administracion">Administración</a>}
      </nav>
      <div className="sesion">
        <span className="sesion-rol">{rol==='admin' ? 'Administrador' : 'Analista'}</span>
        <button className="sec" onClick={cerrar}>Cerrar sesión</button>
      </div>
    </div>
  </header>
  <main className="dashboard" id="contenido" tabIndex={-1}>
  <section id="observaciones" aria-labelledby="titulo-observaciones">
    <div className="encabezado-pagina">
      <div>
        <h1 id="titulo-observaciones">Riesgo de incendios</h1>
        <p>Zonas de peligro meteorológico y señales de calor por verificar en Perú.</p>
      </div>
      <div className="acciones-encabezado">
        <span className="hora-local">Perú <span>UTC−05</span></span>
        <button className="sec" disabled={busy} onClick={actualizar}><span aria-hidden="true" className="icono-actualizar">↻</span> Actualizar vista</button>
      </div>
    </div>
    {error && <p role="alert" className="error">{error}</p>}
    <Fuentes fuentes={vigilancia?.fuentes} boletinVigente={Boolean(peligro)}/>
    <div className="espacio-monitoreo">
      <div className="cartografia">
        <Suspense fallback={<div className="mapa-panel mapa-carga" role="status">Preparando mapa…</div>}>
          <Mapa puntos={puntos} evaluaciones={evaluaciones} zonas={peligro?.zonas ?? []} verFocos={verFocos} verPeligro={verPeligro}/>
        </Suspense>
        <div className="lectura-mapa" aria-label="Cómo leer el mapa">
          <div><span className="marca-foco" aria-hidden="true"/><div><strong>Foco de calor</strong><p>Anomalía satelital que requiere verificación en campo.</p></div></div>
          <div><span className="marca-peligro" aria-hidden="true"/><div><strong>Peligro meteorológico</strong><p>Condiciones que favorecen la propagación del fuego.</p></div></div>
        </div>
      </div>
      <aside className="panel-consulta" id="filtros-consulta" aria-label="Controles y avisos de vigilancia" tabIndex={-1}>
        <div className="panel-capas">
          <h2 id="titulo-capas">Capas del mapa</h2>
          <div className="controles-capas" role="group" aria-labelledby="titulo-capas">
            <button type="button" className="boton-capa" aria-pressed={verFocos} onClick={()=>setVerFocos(visible=>!visible)}>
              <span className="marca-foco" aria-hidden="true"/> Focos de calor
            </button>
            <button type="button" className="boton-capa" aria-pressed={verPeligro} onClick={()=>setVerPeligro(visible=>!visible)}>
              <span className="marca-peligro" aria-hidden="true"/> Peligro meteorológico
            </button>
          </div>
        </div>
        <div className="panel-filtros">
          <h2>Filtrar focos de calor</h2>
          <div className="campos-consulta">
            <label>Desde<input type="date" value={desde} onChange={e=>{setOffset(0);setDesde(e.target.value);}}/></label>
            <label>Hasta<input type="date" value={hasta} onChange={e=>{setOffset(0);setHasta(e.target.value);}}/></label>
            <label>Fuente<select value={fuente} onChange={e=>{setOffset(0);setFuente(e.target.value);}}><option value="SERFOR">SERFOR</option><option value="NASA_FIRMS">NASA FIRMS</option><option value="FIXTURE_DEMO">Historial de prueba</option></select></label>
          </div>
          <div className="sync">
            <label><input type="checkbox" checked={auto} onChange={e=>setAuto(e.target.checked)}/> Refrescar vista cada 30 s</label>
            <p>{ultima ? <>Última lectura <Fecha valor={ultima}/></> : 'Sin consultas completadas'}</p>
          </div>
        </div>
        <ResumenVigilancia peligro={peligro} estado={vigilancia?.fuentes?.peligro?.estado} totalAvisos={avisos.length}/>
      </aside>
    </div>
  </section>
  <Avisos avisos={avisos} puntos={puntos} cargando={busy}/>
  <section className="panel-datos" id="registro" aria-labelledby="titulo-registro">
      <div className="panel-datos-cabecera">
        <div><h2 id="titulo-registro">Registro de focos</h2>
          {busy && <p role="status" className="nota">Cargando…</p>}
          {!busy && !puntos.length && <p className="nota">No se encontraron focos para estos filtros.</p>}
        </div>
        <button className="sec" onClick={exportar}>Exportar CSV</button>
      </div>
      <div className="tabla">
        <table aria-labelledby="titulo-registro">
          <thead><tr><th scope="col">Fecha de observación</th><th scope="col">Ubicación</th><th scope="col">Latitud</th><th scope="col">Longitud</th><th scope="col">Fuente</th></tr></thead>
          <tbody>{puntos.map(p=><tr key={p.id}><td><Fecha valor={p.fecha} hora={p.original?.fecha_precision!=='dia'}/></td><td>{lugar(p)||'—'}</td><td>{p.latitud}</td><td>{p.longitud}</td><td>{p.fuente}</td></tr>)}</tbody>
        </table>
      </div>
      <div className="paginacion">
        <span>Página {offset/100+1}</span>
        <div className="acciones">
          <button className="sec" disabled={!offset||busy} onClick={()=>setOffset(Math.max(0,offset-100))}>Anterior</button>
          <button className="sec" disabled={puntos.length<100||busy} onClick={()=>setOffset(offset+100)}>Siguiente</button>
        </div>
      </div>
  </section>
  {rol==='admin'&&<section id="administracion"><h2>Administración</h2><form className="filtros" onSubmit={crear}><label>Nuevo usuario<input required value={nuevo} onChange={e=>setNuevo(e.target.value)}/></label><label>Contraseña de prueba<input type="password" minLength={12} required value={nuevaClave} onChange={e=>setNuevaClave(e.target.value)}/></label><label>Rol<select value={nuevoRol} onChange={e=>setNuevoRol(e.target.value)}><option>analista</option><option>admin</option></select></label><button>Crear usuario</button></form><div className="tabla"><table><thead><tr><th>Usuario</th><th>Rol</th><th>Activo</th><th>Operación</th></tr></thead><tbody>{usuarios.map(u=><tr key={u.usuario}><td>{u.usuario}</td><td>{u.rol}</td><td>{u.activo?'Sí':'No'}</td><td>{u.usuario!==usuario&&<><button className="sec" onClick={()=>editar(u,u.rol,!u.activo)}>{u.activo?'Desactivar':'Activar'}</button> <button className="sec" onClick={()=>editar(u,u.rol==='admin'?'analista':'admin',Boolean(u.activo))}>Cambiar rol</button></>}</td></tr>)}</tbody></table></div><h3>Auditoría reciente</h3><div className="tabla"><table><thead><tr><th>Actor</th><th>Acción</th><th>Objetivo</th><th>Fecha</th></tr></thead><tbody>{auditoria.map(a=><tr key={a.id}><td>{a.actor}</td><td>{a.accion}</td><td>{a.objetivo}</td><td>{a.fecha}</td></tr>)}</tbody></table></div></section>}
  <footer>Incendios EDA Perú <a href="#observaciones">Volver al mapa</a></footer>
  </main>
  </>;
}
