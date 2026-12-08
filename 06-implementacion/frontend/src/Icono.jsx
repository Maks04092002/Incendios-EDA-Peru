import React, { useState } from 'react';

const trazos = {
  weather:<path d="M8 17a4 4 0 0 1 0-8 5 5 0 0 1 9-1 4.5 4.5 0 1 1 1 9zM8 21h8"/>,
  activity:<path d="M3 17h18M4 13l5-4 4 3 6-7"/>,
  map:<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15"/>,
  list:<path d="M4 6h16M4 12h16M4 18h16M8 4v16"/>,
  bell:<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4"/>,
  layers:<path d="m3 8 9-5 9 5-9 5zm0 4 9 5 9-5M3 16l9 5 9-5"/>,
  user:<><circle cx="12" cy="7" r="3"/><path d="M4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2"/></>,
  refresh:<path d="M20 8a8 8 0 1 0 .5 7M20 3v5h-5"/>,
  download:<path d="M12 3v12m-4-4 4 4 4-4M4 17v4h16v-4"/>,
  aim:<><circle cx="12" cy="12" r="7"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4"/><circle cx="12" cy="12" r="2"/></>,
  search:<><circle cx="10" cy="10" r="5"/><path d="m14 14 5 5"/></>,
};

export default function Icono({ nombre }) {
  return <svg className="icono" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{trazos[nombre]}</svg>;
}

const recursoAlioth=import.meta.env?.VITE_LOGO_ALIOTH_URL;
const logoAlioth=/^\/marca\/[A-Za-z0-9_-]+\.(svg|webp|png)$/.test(recursoAlioth??'') ? recursoAlioth : null;

export function Marca() {
  const [fallo,setFallo]=useState(false);
  if (logoAlioth && !fallo) return <img src={logoAlioth} className="marca-atlas marca-oficial" alt="Alioth"
    width="40" height="40" onError={()=>setFallo(true)}/>;

  return <svg className="marca-atlas" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
    <path strokeLinecap="round" strokeLinejoin="round" d="M8 31c0-12 7-22 24-24 0 13-6 22-19 22H9m-2 5c4-6 8-11 17-17M15 24c3 .5 6 0 9-2m-5-2c0-2 .4-4 1.5-6"/>
    <path opacity=".65" strokeLinecap="round" d="M6 20C7 13 12 8 19 5m10 23c-3 5-8 8-14 9"/>
  </svg>;
}
