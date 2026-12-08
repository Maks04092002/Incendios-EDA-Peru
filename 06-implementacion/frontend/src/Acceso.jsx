import React, { useState } from 'react';
import { Marca } from './Icono.jsx';
import paisaje from './assets/selva-editorial.webp';

export default function Acceso({ usuario, password, setUsuario, setPassword, login, busy, error }) {
  const [mostrarRecuperacion, setMostrarRecuperacion] = useState(false);
  return (
    <main className="acceso">
      <section className="acceso-panel" aria-labelledby="acceso-titulo">
        <div className="acceso-contenido">
          <h1 id="acceso-titulo">Ingresa al panel</h1>
          <p className="acceso-descripcion">Accede al espacio de vigilancia geoespacial del Perú.</p>
          <form className="acceso-formulario" onSubmit={login} aria-busy={busy}>
            <label>
              Usuario
              <input
                name="usuario"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                value={usuario}
                onChange={e => setUsuario(e.target.value)}
                required
              />
            </label>
            <label>
              Contraseña
              <input
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
              />
            </label>
            {error && <p className="acceso-error" role="alert">{error}</p>}
            <button type="submit" disabled={busy}>{busy ? 'Ingresando…' : 'Iniciar sesión'}</button>
            <button type="button" className="sec acceso-recuperar" aria-expanded={mostrarRecuperacion}
              aria-controls="acceso-recuperacion" onClick={() => setMostrarRecuperacion(actual => !actual)}>
              {mostrarRecuperacion ? 'Ocultar ayuda' : '¿Olvidaste tu contraseña?'}
            </button>
          </form>
          <div className="acceso-recuperacion" id="acceso-recuperacion" hidden={!mostrarRecuperacion} role="status">
            <strong>Recuperar el acceso</strong>
            <p>Solicita al administrador del sistema que restablezca tu contraseña. Indícale tu nombre de usuario.</p>
          </div>
          <dl className="acceso-fuentes">
            <div><dt>Focos satelitales</dt><dd>Señales de calor de SERFOR y NASA FIRMS que requieren verificación.</dd></div>
            <div><dt>Peligro meteorológico</dt><dd>Condiciones de propagación según el boletín de SENAMHI.</dd></div>
          </dl>
        </div>
      </section>

      <section className="acceso-territorio" aria-labelledby="acceso-territorio-titulo">
        <img className="acceso-imagen" src={paisaje} alt="" width="1260" height="840" fetchpriority="high" />
        <p className="acceso-marca"><Marca /> Incendios EDA Perú</p>
        <div className="acceso-territorio-contenido">
          <h2 id="acceso-territorio-titulo">Observar el territorio.</h2>
          <p>Focos satelitales y condiciones ambientales en el Perú.</p>
        </div>
        <p className="acceso-aclaracion">Ilustración editorial inspirada en la Amazonía</p>
      </section>
    </main>
  );
}
