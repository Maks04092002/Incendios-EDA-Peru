import React from 'react';

const paisaje = `${import.meta.env?.BASE_URL ?? '/'}vigilancia-peru.webp`;

export default function Acceso({ usuario, password, setUsuario, setPassword, login, busy, error }) {
  return (
    <main className="acceso">
      <section className="acceso-panel" aria-labelledby="acceso-titulo">
        <div className="acceso-contenido">
          <p className="acceso-marca">
            <span className="acceso-marca-icono" aria-hidden="true" />
            Incendios EDA Perú
          </p>
          <h1 id="acceso-titulo">Ingresa al panel</h1>
          <p className="acceso-descripcion">Consulta las zonas de peligro y las señales de calor por verificar.</p>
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
          </form>
        </div>
      </section>

      <section className="acceso-territorio" aria-labelledby="acceso-territorio-titulo">
        <img className="acceso-imagen" src={paisaje} alt="" fetchpriority="high" />
        <div className="acceso-territorio-contenido">
          <h2 id="acceso-territorio-titulo">Riesgo de incendios en el Perú</h2>
          <dl className="acceso-fuentes">
            <div>
              <dt>Focos satelitales</dt>
              <dd>NASA FIRMS y SERFOR publican señales de calor que requieren verificación.</dd>
            </div>
            <div>
              <dt>Peligro meteorológico</dt>
              <dd>SENAMHI identifica zonas con condiciones que favorecen la propagación del fuego.</dd>
            </div>
          </dl>
          <p className="acceso-aclaracion">Paisaje peruano ilustrativo</p>
        </div>
      </section>
    </main>
  );
}
