const URL_PADRON = new URL('./assets/peru-localidades.json', import.meta.url).href;
let padron;

const normalizar = texto => texto.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase().trim().replace(/\s+/g,' ');
const decimal = '[+-]?\\d+(?:[.,]\\d+)?';

export function interpretarCoordenadas(texto) {
  const patron = new RegExp('^(' + decimal + ')\\s*;\\s*(' + decimal + ')$');
  const decimalPunto = '[+-]?\\d+(?:\\.\\d+)?';
  const separador = new RegExp('^(' + decimalPunto + ')(?:\\s*,\\s*|\\s+)(' + decimalPunto + ')$');
  const entrada = texto.trim().replace(/[−–]/g,'-');
  const coincidencia = entrada.match(patron) ?? entrada.match(separador);
  if (!coincidencia) return null;
  const [latitud,longitud] = coincidencia.slice(1).map(valor=>Number(valor.replace(',','.')));
  if (Math.abs(latitud)>85.051129 || Math.abs(longitud)>180) return {invalida:true};
  return {latitud,longitud,nombre:'Coordenadas',region:null};
}

export function coincidenciasLugares(datos, consulta) {
  const objetivo=normalizar(consulta);
  if (objetivo.length<2) return [];
  const resultados=[];
  for (const [nombre,latitud,longitud,codigo,poblacion,tipo] of datos.lugares) {
    const nombreNormal=normalizar(nombre);
    const relevancia=nombreNormal===objetivo ? 3 : nombreNormal.startsWith(objetivo) ? 2 :
      nombreNormal.includes(' '+objetivo) ? 1 : 0;
    if (relevancia) resultados.push({nombre,latitud,longitud,poblacion,tipo,relevancia,region:datos.regiones[codigo]});
  }
  const capital = tipo => tipo==='PPLC' ? 2 : tipo==='PPLA' ? 1 : 0;
  return resultados.sort((a,b)=>b.relevancia-a.relevancia || capital(b.tipo)-capital(a.tipo) ||
    b.poblacion-a.poblacion || a.nombre.localeCompare(b.nombre,'es')).slice(0,8);
}

export async function buscarLugares(consulta, signal) {
  if (!padron) {
    const respuesta=await fetch(URL_PADRON,{signal});
    if(!respuesta.ok) throw new Error('El índice local no está disponible.');
    padron=await respuesta.json();
  }
  return coincidenciasLugares(padron,consulta);
}
