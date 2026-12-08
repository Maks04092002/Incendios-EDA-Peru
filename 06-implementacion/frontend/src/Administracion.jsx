import React, { useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import { Fecha } from './Vigilancia.jsx';
import { SIN_FILAS, useConsulta } from './vigilancia-ux.js';

const SECCIONES = [
  ['usuarios', 'Usuarios'],
  ['auditoria', 'Auditoría'],
  ['configuracion', 'Configuración'],
];

export default function Administracion({ token, usuario, sesionVencida }) {
  const [vista, setVista] = useState('usuarios');
  const [revision, actualizar] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [mensaje, setMensaje] = useState(null);
  const [confirmacion, confirmar] = useState(null);
  const [nuevoRol, setNuevoRol] = useState('analista');
  const [usuarioNuevo, setNuevo] = useState('');
  const [claveNueva, setClave] = useState('');
  const [claveRestablecer, setClaveRestablecer] = useState('');
  const [repetirClave, setRepetirClave] = useState('');
  const [errorRestablecer, setErrorRestablecer] = useState('');
  const mutacion = useRef(null);
  const estado = useConsulta('/api/admin/' + vista, token, revision, sesionVencida);

  useEffect(() => () => mutacion.current?.abort(), []);

  async function escribir(ruta, metodo, cuerpo, confirmacionExitosa) {
    if (mutacion.current) return;
    const controlador = new AbortController();
    mutacion.current = controlador;
    setOcupado(true);
    setMensaje(null);
    try {
      await api(ruta, token, {method: metodo, signal: controlador.signal,
        ...(cuerpo === undefined ? {} : {body:JSON.stringify(cuerpo)})});
      if (controlador.signal.aborted) return;
      actualizar(n => n + 1);
      confirmar(null);
      setMensaje({ texto: confirmacionExitosa });
      return true;
    } catch (error) {
      if (controlador.signal.aborted) return;
      if (error.status === 401) sesionVencida();
      else setMensaje({ error:true, texto:error.message });
    } finally {
      mutacion.current = null;
      if (!controlador.signal.aborted) setOcupado(false);
    }
  }

  async function crear(evento) {
    evento.preventDefault();
    if (await escribir('/api/admin/usuarios','POST',{usuario:usuarioNuevo,password:claveNueva,rol:nuevoRol},'Usuario creado.')) {
      setNuevo('');
      setClave('');
    }
  }

  function descartarConfirmacion() {
    confirmar(null);
    setClaveRestablecer('');
    setRepetirClave('');
    setErrorRestablecer('');
  }

  async function restablecer(evento) {
    evento.preventDefault();
    if (claveRestablecer !== repetirClave) {
      setErrorRestablecer('Las contraseñas no coinciden.');
      return;
    }
    const objetivo = confirmacion.usuario;
    if (await escribir(confirmacion.ruta, 'POST', {password: claveRestablecer},
      `Contraseña de ${objetivo} restablecida. Se revocaron sus sesiones anteriores.`)) {
      setClaveRestablecer('');
      setRepetirClave('');
      setErrorRestablecer('');
    }
  }

  function preparar(u, operacion) {
    const ruta = '/api/admin/usuarios/' + encodeURIComponent(u.usuario);
    descartarConfirmacion();
    setMensaje(null);
    if (operacion === 'clave') {
      confirmar({ ruta:ruta+'/restablecer-clave', usuario:u.usuario, tipo:'clave',
        texto:`Restablecer la contraseña de ${u.usuario}` });
      return;
    }
    if (operacion === 'revocar') {
      confirmar({ ruta:ruta+'/revocar-sesiones', metodo:'POST', texto:`Revocar las sesiones de ${u.usuario}` });
      return;
    }
    const cuerpo = {rol:u.rol,activo:u.activo};
    if (operacion === 'rol') cuerpo.rol = u.rol === 'admin' ? 'analista' : 'admin';
    else cuerpo.activo = !u.activo;
    confirmar({ ruta, metodo:'PATCH', cuerpo, texto:operacion === 'rol'
      ? `Cambiar el rol de ${u.usuario} a ${cuerpo.rol}`
      : `${cuerpo.activo ? 'Activar' : 'Desactivar'} la cuenta de ${u.usuario}` });
  }

  return <div className="ux-seccion">
    <div className="ux-grupo" role="group" aria-label="Secciones de administración">
      {SECCIONES.map(([id,titulo])=><button className="sec" type="button" key={id} aria-pressed={vista===id}
        onClick={()=>{setVista(id); descartarConfirmacion(); setMensaje(null);}}>{titulo}</button>)}
    </div>
    {estado.cargando && <p role="status" className="estado-carga">Cargando {vista}…</p>}
    {estado.error && <p role="alert" className="error">{estado.error} <button className="sec" onClick={()=>actualizar(n=>n+1)}>Reintentar</button></p>}
    {mensaje && <p role={mensaje.error?'alert':'status'} className={mensaje.error?'error':'estado-confirmado'}>{mensaje.texto}</p>}
    {confirmacion && <section className="ux-confirmacion" aria-label="Confirmar operación">
      <p>{confirmacion.texto}. {confirmacion.tipo === 'clave'
        ? 'Se cerrarán todas las sesiones anteriores de esta cuenta.'
        : confirmacion.cuerpo && 'El cambio de rol o estado invalida las sesiones previas.'}</p>
      {confirmacion.tipo === 'clave' ? <form className="ux-restablecer" onSubmit={restablecer} aria-busy={ocupado}>
        <label>Nueva contraseña<input type="password" autoComplete="new-password" required minLength={12} maxLength={128}
          value={claveRestablecer} onChange={e=>{setClaveRestablecer(e.target.value);setErrorRestablecer('');}}/></label>
        <label>Confirmar nueva contraseña<input type="password" autoComplete="new-password" required minLength={12} maxLength={128}
          value={repetirClave} onChange={e=>{setRepetirClave(e.target.value);setErrorRestablecer('');}}/></label>
        {errorRestablecer && <p className="error" role="alert">{errorRestablecer}</p>}
        <div className="ux-grupo">
          <button type="submit" disabled={ocupado}>Confirmar restablecimiento</button>
          <button type="button" className="sec" disabled={ocupado} onClick={descartarConfirmacion}>Cancelar</button>
        </div>
      </form> : <div className="ux-grupo">
        <button type="button" disabled={ocupado} onClick={() => escribir(confirmacion.ruta,confirmacion.metodo,confirmacion.cuerpo,'Operación aplicada.')}>Confirmar operación</button>
        <button type="button" className="sec" disabled={ocupado} onClick={descartarConfirmacion}>Cancelar</button>
      </div>}
    </section>}
    {vista==='usuarios' && <>
      <h2>Gestión de usuarios</h2>
      <form className="filtros" onSubmit={crear} aria-busy={ocupado}>
        <label>Nuevo usuario<input autoComplete="off" required minLength={3} maxLength={64} pattern="[a-zA-Z0-9_.\-]{3,64}" value={usuarioNuevo} onChange={e=>setNuevo(e.target.value)}/></label>
        <label>Contraseña inicial<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={claveNueva} onChange={e=>setClave(e.target.value)}/></label>
        <label>Rol<select value={nuevoRol} onChange={e=>setNuevoRol(e.target.value)}><option>analista</option><option>admin</option></select></label>
        <button disabled={ocupado}>Crear usuario</button>
      </form>
      <div className="tabla" role="region" tabIndex={0} aria-label="Cuentas y permisos">
        <table><thead><tr><th scope="col">Usuario</th><th scope="col">Rol</th><th scope="col">Estado</th><th scope="col">Operaciones</th></tr></thead>
          <tbody>{(estado.datos ?? SIN_FILAS).map(u=><tr key={u.usuario}><th scope="row">{u.usuario}</th><td>{u.rol}</td><td>{u.activo?'Activa':'Inactiva'}</td><td>
            {u.usuario!==usuario && <><button className="sec" disabled={ocupado} onClick={()=>preparar(u,'estado')}>{u.activo?'Desactivar':'Activar'}</button>{' '}
            <button className="sec" disabled={ocupado} onClick={()=>preparar(u,'rol')}>Cambiar rol</button>{' '}</>}
            <button className="sec" disabled={ocupado} onClick={()=>preparar(u,'clave')}>Restablecer contraseña</button>{' '}
            <button className="sec" disabled={ocupado} onClick={()=>preparar(u,'revocar')}>Revocar sesiones</button>
          </td></tr>)}</tbody>
        </table>
      </div>
      {estado.datos?.length===0 && <p role="status">No hay usuarios registrados.</p>}
    </>}
    {vista==='auditoria' && <>
      <h2>Auditoría reciente</h2>
      {estado.datos?.length===0 && <p role="status">Aún no hay operaciones auditadas.</p>}
      {estado.datos?.length>0 && <div className="tabla" role="region" tabIndex={0} aria-label="Operaciones auditadas">
        <table><thead><tr><th scope="col">Actor</th><th scope="col">Acción</th><th scope="col">Objetivo</th><th scope="col">Fecha (Perú)</th></tr></thead>
          <tbody>{estado.datos.map(a=><tr key={a.id}><td>{a.actor}</td><td>{a.accion}</td><td>{a.objetivo}</td><td><Fecha valor={a.fecha}/></td></tr>)}</tbody>
        </table>
      </div>}
    </>}
    {vista==='configuracion' && <>
      <h2>Configuración de alertas experimentales</h2>
      <p className="nota">Solo afecta las notificaciones simuladas de nuevas evaluaciones de prueba.</p>
      {estado.datos && <label className="ux-check"><input type="checkbox" checked={estado.datos.alertas_demo}
        disabled={ocupado||estado.cargando} onChange={e=>escribir('/api/admin/configuracion','PATCH',{alertas_demo:e.target.checked},'Configuración guardada.')}/>
        Habilitar notificaciones simuladas</label>}
    </>}
  </div>;
}
