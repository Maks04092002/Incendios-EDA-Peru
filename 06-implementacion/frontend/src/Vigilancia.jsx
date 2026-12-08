import React from 'react';

const ESTADOS = {
  pendiente: 'En espera', actualizando: 'Consultando', disponible: 'Disponible',
  error: 'Sin actualización', deshabilitada: 'Desactivada', sin_configurar: 'Sin configurar',
};
const NIVELES = { extremo: 'Extremo', muy_alto: 'Muy alto', alto: 'Alto' };
const opcionesFecha = { timeZone: 'America/Lima', day: '2-digit', month: 'short', year: 'numeric' };
const fechaPeru = new Intl.DateTimeFormat('es-PE', opcionesFecha);
const horaPeru = new Intl.DateTimeFormat('es-PE', { ...opcionesFecha, hour: '2-digit', minute: '2-digit' });

export function ayerEnPeru() {
  return new Date(Date.now() - (24 + 5) * 60 * 60 * 1000).toISOString().slice(0, 10);
}

export function Fecha({ valor, hora = true }) {
  const fecha = new Date(valor);
  return valor && Number.isFinite(+fecha)
    ? <time dateTime={fecha.toISOString()}>{(hora ? horaPeru : fechaPeru).format(fecha)}</time>
    : '—';
}

function EstadoFuente({ etiqueta, datos, esperandoBoletin, mostrarConsulta }) {
  const { estado, ultima_actualizacion: actualizada, ultima_consulta: consulta } = datos ?? {};
  const estadoVisible = esperandoBoletin && estado === 'pendiente' ? 'Esperando boletín vigente'
    : esperandoBoletin && estado === 'disponible' ? 'Sin boletín vigente'
      : ESTADOS[estado] ?? 'Sin datos de estado';
  return <div className="fuente-vigilancia">
    <div><strong>{etiqueta}</strong><span className="fuente-estado" data-estado={estado}>
      {estadoVisible}
    </span></div>
    <span>{estado === 'sin_configurar' ? 'La clave se configura en el servidor.'
      : esperandoBoletin ? 'Esperando el boletín vigente de SENAMHI.'
      : actualizada ? <>Última actualización <Fecha valor={actualizada}/></> : 'Sin actualización registrada'}</span>
    {mostrarConsulta && <span>{consulta ? <>Última consulta <Fecha valor={consulta}/> (hora de Perú)</>
      : 'Aún no se registra una consulta.'}</span>}
  </div>;
}

export function Fuentes({ fuentes, boletinVigente }) {
  const senamhi = fuentes?.peligro;
  const esperandoBoletin = !boletinVigente && ['pendiente', 'actualizando', 'error', 'disponible'].includes(senamhi?.estado);
  return <div className="fuentes-panel" role="group" aria-label="Estado de las fuentes">
    <EstadoFuente etiqueta="SERFOR · Focos de calor" datos={fuentes?.serfor}/>
    <EstadoFuente etiqueta="NASA FIRMS · Focos de calor" datos={fuentes?.nasa}/>
    <EstadoFuente etiqueta="SENAMHI · Peligro meteorológico" datos={senamhi} esperandoBoletin={esperandoBoletin} mostrarConsulta/>
  </div>;
}

export function ResumenVigilancia({ peligro, estado, totalAvisos, avisosDisponibles=true, resumenSolo=false }) {
  const zonas = peligro?.zonas ?? [];
  return <div className="panel-resumen">
    <h2>Avisos preventivos</h2>
    <p className="nota">Peligro meteorológico · SENAMHI</p>
    {peligro ? <>
      {zonas.length ? <dl className="indicadores">{Object.entries(NIVELES).map(([nivel, nombre]) =>
        <div key={nivel}><dt><i className={'nivel-marca ' + nivel} aria-hidden="true"/>{nombre}</dt>
          <dd>{zonas.filter(zona => zona.nivel === nivel).length}</dd></div>)}</dl>
        : <p className="estado-vacio">El producto vigente no reporta áreas en los niveles altos.</p>}
      <p className="nota vigencia">Vigente hasta <Fecha valor={peligro.valido_hasta}/> (Perú). Hasta {peligro.limite_por_nivel ?? 12} áreas principales por nivel.</p>
    </> : <p className="estado-vacio">{estado === 'actualizando'
      ? 'Consultando el producto de SENAMHI.'
      : estado === 'pendiente' ? 'Esperando el boletín vigente de SENAMHI.'
      : 'El panel no tiene un producto vigente de SENAMHI.'}</p>}
    {!resumenSolo && <div className="resumen-focos">
      <h2>Focos para verificar</h2>
      <p className="nota">Avisos de los últimos dos días</p>
      <p className="total-focos" aria-label={avisosDisponibles?undefined:'Sin lectura de avisos'}>{avisosDisponibles?(totalAvisos === 100?'100+':totalAvisos):'—'}</p>
      <a href="#alertas">Consultar avisos de revisión</a>
    </div>}
  </div>;
}

export function lugar(punto) {
  const datos = punto?.original;
  if (!datos) return '';
  return [...new Set([datos.distrito, datos.provincia, datos.departamento].filter(Boolean))].join(', ');
}

function coordenadas(punto) {
  const valores = [punto.latitud, punto.longitud];
  return valores.every(Number.isFinite) ? valores.map(valor => valor.toFixed(4)).join(', ') : '—';
}

export function Avisos({ avisos, puntos, cargando }) {
  const porId = new Map(puntos.map(punto => [punto.id, punto]));
  return <section id="alertas" aria-labelledby="titulo-alertas">
    <h2 id="titulo-alertas">Avisos de revisión</h2>
    <p className="nota">Observaciones de SERFOR y NASA FIRMS. Las fuentes pueden publicar un mismo foco.</p>
    {avisos.length ? <ul className="lista-avisos">{avisos.slice(0, 8).map(aviso => <li key={aviso.id}>
      <div><strong>{lugar(porId.get(aviso.punto_id)) || coordenadas(aviso)}</strong>
        <p className="nota"><Fecha valor={aviso.fecha} hora={aviso.fuente === 'NASA_FIRMS'}/> · {aviso.fuente === 'NASA_FIRMS' ? 'NASA FIRMS' : 'SERFOR'}</p></div>
      <span className="prioridad">Por verificar</span>
    </li>)}</ul> : <p className="estado-vacio">{cargando ? 'Consultando avisos…' : 'No hay avisos recientes para mostrar.'}</p>}
    {avisos.length > 8 && <p className="nota">Se muestran los 8 avisos más recientes. <a href="#registro">Ver el registro de focos.</a></p>}
  </section>;
}
