import React, { useEffect, useRef, useState } from 'react';
import { buscarLugares, interpretarCoordenadas } from './busqueda-territorial.js';
import Icono from './Icono.jsx';

export default function BusquedaTerritorial({lista, onSeleccionar, foco}) {
  const [texto, setTexto]=useState('');
  const [estado,setEstado]=useState(null);
  const solicitud=useRef(null);
  useEffect(()=>()=>solicitud.current?.abort(),[]);

  function elegir(lugar) {
    const etiqueta=lugar.region ? lugar.nombre+' · '+lugar.region : lugar.nombre;
    onSeleccionar({...lugar,etiqueta});
    setEstado({mensaje:'Mapa centrado en '+etiqueta+'.'});
    foco?.();
  }

  async function enviar(evento) {
    evento.preventDefault();
    solicitud.current?.abort();
    const limpio=texto.trim();
    const coordenadas=interpretarCoordenadas(limpio);
    if(coordenadas?.invalida) return setEstado({mensaje:'Coordenadas fuera del área representable.'});
    if(coordenadas) return elegir(coordenadas);
    if(limpio.length<2) return setEstado({mensaje:'Escribe dos o más caracteres o una pareja de coordenadas.'});
    const controller=new AbortController();
    solicitud.current=controller;
    setEstado({mensaje:'Buscando localidades…'});
    try {
      const lugares=await buscarLugares(limpio,controller.signal);
      if (!controller.signal.aborted) setEstado({lugares,mensaje:lugares.length ? lugares.length+' resultados.' : 'Sin localidades coincidentes en Perú.'});
    } catch(error) {
      if (!controller.signal.aborted) setEstado({mensaje:error.message});
    }
  }

  return <div className="busqueda-territorial">
    <form onSubmit={enviar} role="search" aria-label="Búsqueda territorial">
      <label htmlFor="buscar-lugar">Ciudad, localidad o coordenadas</label>
      <div className="busqueda-territorial-campo">
        <input id="buscar-lugar" aria-describedby="buscar-formatos" value={texto} maxLength={90}
          onChange={e=>{solicitud.current?.abort();setTexto(e.target.value);setEstado(null);}}
          placeholder="Lima o −12.04318, −77.02824" />
        <button type="submit" disabled={!lista}><Icono nombre="search"/>Buscar</button>
      </div>
      <p id="buscar-formatos" className="nota">Latitud, longitud en grados decimales. <a href="https://www.geonames.org/" target="_blank" rel="noreferrer">GeoNames</a>.</p>
    </form>
    {estado && <p className="nota" role="status">{estado.mensaje}</p>}
    {estado?.lugares?.length>0 && <ul className="busqueda-territorial-lista" aria-label="Resultados de localidades">
      {estado.lugares.map(lugar=><li key={`${lugar.nombre}|${lugar.latitud}|${lugar.longitud}`}>
        <button type="button" className="sec" onClick={()=>elegir(lugar)}>
          <strong>{lugar.nombre}</strong><small>{lugar.region ?? 'Perú'} · {lugar.latitud}, {lugar.longitud}</small>
        </button>
      </li>)}
    </ul>}
  </div>;
}
