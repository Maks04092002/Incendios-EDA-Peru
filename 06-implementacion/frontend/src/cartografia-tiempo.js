const WMTS = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best';
const dia = 86_400_000;

export const TIEMPO = {
  viirs:{titulo:'Imagen reciente VIIRS', capa:'VIIRS_NOAA20_CorrectedReflectance_TrueColor',
    z:9, extension:'jpeg', tipo:'Observación diaria NOAA-20 en color natural; puede presentar nubes o zonas sin datos.'},
  lluvia:{titulo:'Precipitación IMERG', capa:'IMERG_Precipitation_Rate',
    z:6, extension:'png', tipo:'Estimación satelital de tasa de precipitación (mm/h), producto diario.',
    leyenda:'https://gibs.earthdata.nasa.gov/legends/GPM_Precipitation_Rate_H.png'},
};

const fechas = new Map();

export async function fuenteTemporal(producto, signal) {
  const {capa,z,extension,titulo} = TIEMPO[producto];
  const matrix = 'GoogleMapsCompatible_Level' + z;
  const limite = new Date(Date.now()-dia).toISOString().slice(0,10);
  const desde = new Date(Date.now()-7*dia).toISOString().slice(0,10);
  let fecha = fechas.get(producto)?.limite === limite ? fechas.get(producto).fecha : null;
  if (!fecha) {
    const dominio = `${WMTS}/1.0.0/${capa}/default/${matrix}/all/${desde}--${limite}.xml`;
    const respuesta = await fetch(dominio, {signal,credentials:'omit'});
    if (!respuesta.ok) throw new Error('HTTP ' + respuesta.status);
    const documento = new DOMParser().parseFromString(await respuesta.text(),'application/xml');
    const valores = documento.getElementsByTagNameNS('*','Domain')[0]?.textContent ?? '';
    // El descriptor puede listar fechas individuales o intervalos inicio/fin/P1D.
    fecha = valores.split(',').map(periodo=>{
      const [inicio,fin] = periodo.trim().split('/');
      return fin || inicio;
    }).filter(valor=>/^\d{4}-\d{2}-\d{2}$/.test(valor) && valor>=desde && valor<=limite).sort().at(-1);
    if (!fecha) throw new Error('Sin cobertura temporal de los últimos siete días');
    fechas.set(producto,{limite,fecha});
  }
  return {fecha, fuente:{
    type:'raster', scheme:'xyz', tileSize:256, minzoom:0, maxzoom:z,
    tiles:[`${WMTS}/${capa}/default/${fecha}/${matrix}/{z}/{y}/{x}.${extension}`],
    attribution:`<a href="https://www.earthdata.nasa.gov/data/projects/gibs" target="_blank" rel="noopener">NASA GIBS · ${titulo}</a>`,
  }};
}
