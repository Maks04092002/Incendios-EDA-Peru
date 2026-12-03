import React,{useState,useEffect,useCallback,useRef} from 'react';
import Mapa from './Mapa.jsx';
import {api,json} from './api.js';

export default function App(){
  const [token,setToken]=useState(''),[rol,setRol]=useState(''),[usuario,setUsuario]=useState('admin'),[password,setPassword]=useState('');
  const [puntos,setPuntos]=useState([]),[evaluaciones,setEvaluaciones]=useState([]),[alertas,setAlertas]=useState([]);
  const [desde,setDesde]=useState(''),[hasta,setHasta]=useState(''),[fuente,setFuente]=useState(''),[offset,setOffset]=useState(0);
  const [error,setError]=useState(''),[mensaje,setMensaje]=useState(''),[busy,setBusy]=useState(false),[demoAlertas,setDemoAlertas]=useState(false);
  const [usuarios,setUsuarios]=useState([]),[auditoria,setAuditoria]=useState([]),[nuevo,setNuevo]=useState(''),[nuevaClave,setNuevaClave]=useState(''),[nuevoRol,setNuevoRol]=useState('analista');
  const [ultima,setUltima]=useState(null), [auto,setAuto]=useState(true);
  const secuencia=useRef(0), enCurso=useRef(false);
  const filtro=useCallback(()=>{const q=new URLSearchParams();if(desde)q.set('desde',desde+'T00:00:00Z');if(hasta)q.set('hasta',hasta+'T23:59:59Z');if(fuente)q.set('fuente',fuente);return q;},[desde,hasta,fuente]);
  const cerrar=()=>{secuencia.current++;enCurso.current=false;setBusy(false);setUltima(null);setToken('');setRol('');setPuntos([]);setEvaluaciones([]);setAlertas([]);setUsuarios([]);setAuditoria([]);setDemoAlertas(false);setMensaje('');setOffset(0);};
  const fallo=e=>{setError(e.message);if(e.status===401&&token)cerrar();};
  const actualizar=useCallback(async(silencioso=false)=>{
    const id=++secuencia.current;
    if(!token){enCurso.current=false;return;}
    enCurso.current=true;
    if(silencioso!==true)setBusy(true);setError('');
    try{
      const q=filtro();q.set('limite','100');q.set('offset',String(offset));
      const [p,a]=await Promise.all([json('/api/puntos-calor?'+q,token),json('/api/alertas?limite=100',token)]);
      const eq=new URLSearchParams({limite:'500'});p.forEach(x=>eq.append('punto_ids',x.id));
      const resultados=p.length?await json('/api/evaluaciones?'+eq,token):[];
      if(id!==secuencia.current)return;
      setPuntos(p);setEvaluaciones(resultados);setAlertas(a);setUltima(new Date());
      if(rol==='admin'){
        const [conf,us,au]=await Promise.all([json('/api/admin/configuracion',token),json('/api/admin/usuarios',token),json('/api/admin/auditoria',token)]);
        if(id!==secuencia.current)return;
        setDemoAlertas(conf.alertas_demo);setUsuarios(us);setAuditoria(au);
      }
    }catch(e){if(id===secuencia.current){setError(e.message);if(e.status===401){setToken('');setRol('');setUltima(null);}}}finally{if(id===secuencia.current){enCurso.current=false;setBusy(false);}}
  },[token,rol,filtro,offset]);
  useEffect(()=>{actualizar();return ()=>{secuencia.current++;enCurso.current=false;};},[actualizar]);
  useEffect(()=>{if(!token||!auto)return;const timer=setInterval(()=>{if(!enCurso.current&&!document.hidden)actualizar(true);},30000);return ()=>clearInterval(timer);},[token,auto,actualizar]);
  async function login(e){e.preventDefault();setBusy(true);setError('');try{const r=await json('/api/auth/login','',{method:'POST',body:JSON.stringify({usuario,password})});setRol(r.rol);setToken(r.access_token);setPassword('');}catch(e){fallo(e);}finally{setBusy(false);}}
  async function ingesta(tipo){setBusy(true);setError('');setMensaje('');try{const r=await json('/api/ingesta',token,{method:'POST',body:JSON.stringify({fuente:tipo,dias:1})});setMensaje(`Publicaciones aceptadas: ${r.publicados}. Rechazadas: ${r.rechazados}. El procesamiento es asíncrono; pulsa Actualizar o espera la consulta automática.`);}catch(e){fallo(e);}finally{setBusy(false);}}
  async function configurar(){try{await json('/api/admin/configuracion',token,{method:'PATCH',body:JSON.stringify({alertas_demo:!demoAlertas})});await actualizar();}catch(e){fallo(e);}}
  async function exportar(){try{const r=await api('/api/puntos-calor/exportar?'+filtro(),token);const u=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=u;a.download='puntos-calor.csv';a.click();URL.revokeObjectURL(u);}catch(e){fallo(e);}}
  async function crear(e){e.preventDefault();try{await json('/api/admin/usuarios',token,{method:'POST',body:JSON.stringify({usuario:nuevo,password:nuevaClave,rol:nuevoRol})});setNuevo('');setNuevaClave('');await actualizar();}catch(e){fallo(e);}}
  async function editar(u,rol,activo){try{await json('/api/admin/usuarios/'+encodeURIComponent(u.usuario),token,{method:'PATCH',body:JSON.stringify({rol,activo})});await actualizar();}catch(e){fallo(e);}}
  if (!token) return (
    <main className="login">
      <span className="marca-simbolo" aria-hidden="true"/>
      <h1>Incendios EDA Perú</h1>
      <p>Prototipo académico de monitoreo satelital.</p>
      <form onSubmit={login}>
        <label>Usuario<input autoComplete="username" value={usuario} onChange={e=>setUsuario(e.target.value)} required/></label>
        <label>Contraseña<input autoComplete="current-password" type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label>
        <button disabled={busy}>Iniciar sesión</button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
    </main>
  );
  const niveles=new Map(evaluaciones.map(e=>[e.punto_id,e.nivel??'NO EVALUADO']));
  return <>
  <header className="cabecera">
    <div className="cabecera-interior">
      <a className="marca-producto" href="#observaciones">
        <span className="marca-simbolo" aria-hidden="true"/>
        <span>Incendios EDA Perú</span>
      </a>
      <nav className="navegacion" aria-label="Secciones">
        <a href="#observaciones">Monitoreo</a>
        <a href="#alertas">Alertas</a>
        {rol==='admin' && <><a href="#ingesta">Ingesta</a><a href="#administracion">Administración</a></>}
      </nav>
      <div className="sesion">
        <span className="sesion-rol">{rol==='admin' ? 'Administrador' : 'Analista'}</span>
        <button className="sec" onClick={cerrar}>Cerrar sesión</button>
      </div>
    </div>
  </header>
  <main className="dashboard">
  <section id="observaciones" aria-labelledby="titulo-observaciones">
    <div className="encabezado-pagina">
      <div>
        <h1 id="titulo-observaciones">Observaciones</h1>
        <p>Consulta puntos de calor satelitales y sus evaluaciones en el Perú.</p>
      </div>
      <div className="acciones-encabezado">
        <a className="ir-filtros" href="#filtros-consulta">Ir a filtros</a>
        <button className="sec" onClick={exportar}>Exportar CSV</button>
      </div>
    </div>
    {error && <p role="alert" className="error">{error}</p>}
    {mensaje && <p role="status" className="aviso">{mensaje}</p>}
    <div className="espacio-monitoreo">
      <Mapa puntos={puntos} evaluaciones={evaluaciones}/>
      <aside className="panel-consulta" id="filtros-consulta" aria-label="Consulta de observaciones" tabIndex={-1}>
        <div className="panel-filtros">
          <h2>Filtros de consulta</h2>
          <div className="campos-consulta">
            <label>Desde (UTC)<input type="date" value={desde} onChange={e=>{setOffset(0);setDesde(e.target.value);}}/></label>
            <label>Hasta (UTC)<input type="date" value={hasta} onChange={e=>{setOffset(0);setHasta(e.target.value);}}/></label>
            <label>Fuente<select value={fuente} onChange={e=>{setOffset(0);setFuente(e.target.value);}}><option value="">Todas las fuentes</option><option value="FIXTURE_DEMO">Datos de prueba</option><option value="NASA_FIRMS">NASA FIRMS</option></select></label>
          </div>
          <button className="actualizar" disabled={busy} onClick={actualizar}>Actualizar</button>
          <div className="sync">
            <label><input type="checkbox" checked={auto} onChange={e=>setAuto(e.target.checked)}/> Actualizar cada 30 s</label>
            <p>{ultima ? <>Última consulta: <time dateTime={ultima.toISOString()}>{ultima.toLocaleTimeString()}</time></> : 'Sin consultas completadas'}</p>
          </div>
        </div>
        <div className="panel-resumen">
          <h2>Resumen</h2>
          <dl className="indicadores">
            <div><dt>Puntos en la página</dt><dd>{puntos.length}</dd></div>
            <div><dt>Evaluaciones en la página</dt><dd>{evaluaciones.length}</dd></div>
            <div><dt>Alertas de prueba</dt><dd>{alertas.length}</dd></div>
          </dl>
        </div>
      </aside>
    </div>
    <p className="nota-alcance"><strong>Alcance experimental.</strong> Los puntos de calor no confirman incendios. Los datos de prueba son ficticios y las alertas son simuladas. El mapa requiere Internet y aún no incluye capas territoriales oficiales. La actualización consulta registros disponibles.</p>
    <div className="panel-datos" aria-labelledby="titulo-registro">
      <div className="panel-datos-cabecera">
        <h2 id="titulo-registro">Registro de observaciones</h2>
        {busy && <p role="status" className="nota">Cargando…</p>}
        {!busy && !puntos.length && <p className="nota">No hay observaciones para estos filtros.</p>}
      </div>
      <div className="tabla">
        <table aria-labelledby="titulo-registro">
          <thead><tr><th scope="col">Fecha UTC</th><th scope="col">Latitud</th><th scope="col">Longitud</th><th scope="col">Fuente</th><th scope="col">Nivel experimental</th></tr></thead>
          <tbody>{puntos.map(p=><tr key={p.id}><td>{p.fecha}</td><td>{p.latitud}</td><td>{p.longitud}</td><td>{p.fuente}</td><td>{niveles.get(p.id)??'PENDIENTE'}</td></tr>)}</tbody>
        </table>
      </div>
      <div className="paginacion">
        <span>Página {offset/100+1}</span>
        <div className="acciones">
          <button className="sec" disabled={!offset||busy} onClick={()=>setOffset(Math.max(0,offset-100))}>Anterior</button>
          <button className="sec" disabled={puntos.length<100||busy} onClick={()=>setOffset(offset+100)}>Siguiente</button>
        </div>
      </div>
    </div>
  </section>
  {rol==='admin'&&<section id="ingesta"><h2>Operación de ingesta</h2><div className="acciones"><button disabled={busy} onClick={()=>ingesta('demo')}>Cargar datos de prueba</button><button disabled={busy} onClick={()=>ingesta('nasa')}>Consultar NASA FIRMS</button><button className="sec" onClick={configurar}>Alertas DEMO: {demoAlertas?'activadas':'desactivadas'}</button></div><p className="nota">Activa las alertas de prueba antes de la primera ingesta si deseas observar ese flujo. Los eventos repetidos no vuelven a evaluarse en el modo local.</p></section>}
  <section id="alertas"><h2>Alertas de prueba</h2><p className="nota">Últimas 100, independientes del filtro de observaciones.</p>{!alertas.length?<p>Sin alertas registradas.</p>:<div className="tabla"><table><thead><tr><th>Fecha</th><th>Nivel</th><th>Canal</th><th>Estado</th></tr></thead><tbody>{alertas.map(a=><tr key={a.id}><td>{a.fecha}</td><td>{a.nivel}</td><td>{a.canal}</td><td>{a.estado}</td></tr>)}</tbody></table></div>}</section>
  {rol==='admin'&&<section id="administracion"><h2>Administración</h2><form className="filtros" onSubmit={crear}><label>Nuevo usuario<input required value={nuevo} onChange={e=>setNuevo(e.target.value)}/></label><label>Contraseña de prueba<input type="password" minLength={12} required value={nuevaClave} onChange={e=>setNuevaClave(e.target.value)}/></label><label>Rol<select value={nuevoRol} onChange={e=>setNuevoRol(e.target.value)}><option>analista</option><option>admin</option></select></label><button>Crear usuario</button></form><div className="tabla"><table><thead><tr><th>Usuario</th><th>Rol</th><th>Activo</th><th>Operación</th></tr></thead><tbody>{usuarios.map(u=><tr key={u.usuario}><td>{u.usuario}</td><td>{u.rol}</td><td>{u.activo?'Sí':'No'}</td><td>{u.usuario!==usuario&&<><button className="sec" onClick={()=>editar(u,u.rol,!u.activo)}>{u.activo?'Desactivar':'Activar'}</button> <button className="sec" onClick={()=>editar(u,u.rol==='admin'?'analista':'admin',Boolean(u.activo))}>Cambiar rol</button></>}</td></tr>)}</tbody></table></div><h3>Auditoría reciente</h3><div className="tabla"><table><thead><tr><th>Actor</th><th>Acción</th><th>Objetivo</th><th>Fecha</th></tr></thead><tbody>{auditoria.map(a=><tr key={a.id}><td>{a.actor}</td><td>{a.accion}</td><td>{a.objetivo}</td><td>{a.fecha}</td></tr>)}</tbody></table></div></section>}
  <footer>Incendios EDA Perú <span>Prototipo sin uso operativo de emergencia.</span></footer>
  </main>
  </>;
}
