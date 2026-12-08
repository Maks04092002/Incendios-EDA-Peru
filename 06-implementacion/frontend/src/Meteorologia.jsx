import React, { useEffect, useState } from 'react';
import { CAMPOS, DIAS, HORAS, horasFuturas, pronostico } from './meteorologia.js';

const formato = new Intl.NumberFormat('es-PE', {maximumFractionDigits:1});
const reloj = new Intl.DateTimeFormat('es-PE', {timeZone:'America/Lima', dateStyle:'short', timeStyle:'short'});
const cardinales = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'];

function valor(n, unidad) {
  return Number.isFinite(n) ? formato.format(n) + (unidad ? ' ' + unidad : '') : '—';
}

function Tabla({titulo, primera, columnas, filas}) {
  if (!filas.length) return <p className="nota">Sin datos para {titulo.toLowerCase()}.</p>;
  return <details className="meteo-serie">
    <summary>{titulo}</summary>
    <div className="tabla" role="region" aria-label={titulo} tabIndex={0}><table>
      <thead><tr><th scope="col">{primera}</th>{columnas.map(columna=><th scope="col" key={columna}>{columna}</th>)}</tr></thead>
      <tbody>{filas.map(({fecha, etiqueta, valores})=><tr key={fecha}>
        <th scope="row"><time dateTime={fecha}>{etiqueta}</time></th>
        {valores.map((numero, i)=><td key={columnas[i]}>{numero}</td>)}
      </tr>)}</tbody>
    </table></div>
  </details>;
}

function Lectura({actual}) {
  const {datos, recibido, anterior} = actual;
  const obs = datos.current;
  const unidades = datos.current_units ?? {};
  const viento = obs[CAMPOS.direccion];
  const esViento = Number.isFinite(viento);
  const direccion = esViento ? cardinales[Math.round(viento / 45) % 8] : null;
  const mas = (series, campos, indice) => campos.map(campo =>
    valor(datos[series]?.[campo]?.[indice], datos[series + '_units']?.[campo]));
  const horas = horasFuturas(datos).map(({fecha, indice})=>({fecha,etiqueta:fecha.slice(5).replace('T',' · '),
    valores:mas('hourly', HORAS, indice)}));
  const dias = (datos.daily?.time ?? []).map((fecha, indice)=>({fecha,etiqueta:fecha.split('-').reverse().join('/'),
    valores:mas('daily', DIAS, indice)}));
  return <>
    {anterior && <p className="error" role="status">Proveedor indisponible. Se muestra la última consulta guardada.</p>}
    <p className="nota">Estimación de modelo para <time dateTime={obs.time}>{obs.time.replace('T',' ')}</time> (Perú).</p>
    <dl className="meteo-datos">
      {Object.entries({Temperatura:CAMPOS.temperatura, Humedad:CAMPOS.humedad, Nubosidad:CAMPOS.nubes,
        Presión:CAMPOS.presion, Precipitación:CAMPOS.lluvia}).map(([nombre,campo])=>
        <div key={campo}><dt>{nombre}{campo===CAMPOS.lluvia && Number.isFinite(obs.interval) && ` · ${obs.interval/60} min`}</dt>
          <dd>{valor(obs[campo], unidades[campo])}</dd></div>)}
      <div><dt>Viento · desde</dt><dd>
        {esViento && <span className="meteo-rosa" aria-hidden="true" style={{transform:`rotate(${viento}deg)`}}>↑</span>}
        {valor(obs[CAMPOS.viento], unidades[CAMPOS.viento])}{direccion && ` · ${direccion} ${valor(viento, unidades[CAMPOS.direccion])}`}
      </dd></div>
    </dl>
    <Tabla titulo="Pronóstico horario" primera="Hora de Perú" columnas={['Temp.','Prob. lluvia','Viento']} filas={horas}/>
    <Tabla titulo="Pronóstico diario" primera="Fecha" columnas={['Mín.','Máx.','Lluvia']} filas={dias}/>
    <p className="nota meteo-procedencia">Datos <a href="https://open-meteo.com/en/docs" target="_blank" rel="noreferrer">Open-Meteo</a> ·
      Consulta <time dateTime={new Date(recibido).toISOString()}>{reloj.format(recibido)}</time> (Perú).
      {datos.latitude !== undefined && datos.longitude !== undefined && ` Malla del modelo: ${valor(datos.latitude)}°, ${valor(datos.longitude)}°.`}
    </p>
  </>;
}

export default function Meteorologia({ubicacion}) {
  const [intento, reintentar] = useState(0);
  const [estado, setEstado] = useState(null);
  useEffect(()=>{
    const controller = new AbortController();
    setEstado(null);
    pronostico(ubicacion, controller.signal).then(
      datos => { if (!controller.signal.aborted) setEstado({datos}); },
      fallo => { if (!controller.signal.aborted) setEstado({fallo:fallo.message}); },
    );
    return ()=>controller.abort();
  },[ubicacion,intento]);
  return <div aria-busy={!estado} className="meteo-resultados">
    <p className="meteo-coordenadas">{ubicacion.latitud.toFixed(2)}°, {ubicacion.longitud.toFixed(2)}°</p>
    {!estado && <p role="status" className="nota">Consultando la estimación meteorológica…</p>}
    {estado?.fallo && <p role="status" className="error">Meteorología no disponible. {estado.fallo}</p>}
    {estado?.datos && <Lectura actual={estado.datos}/>}
    {(estado?.fallo || estado?.datos?.anterior) &&
      <button type="button" className="sec" onClick={()=>reintentar(n=>n+1)}>Reintentar meteorología</button>}
  </div>;
}
