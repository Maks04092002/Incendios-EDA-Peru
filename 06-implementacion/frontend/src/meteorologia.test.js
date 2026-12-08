import { afterEach, describe, expect, it, jest } from '@jest/globals';
import { horasFuturas, pronostico } from './meteorologia.js';

const originalFetch = global.fetch;
const lectura = {current:{time:'2026-12-05T15:00',temperature_2m:0},
  hourly:{time:['2026-12-05T14:00','2026-12-05T15:00','2026-12-05T16:00']}};
const respuesta = {ok:true, status:200, json:async()=>lectura};
const señal = ()=>new AbortController().signal;
afterEach(()=>{global.fetch=originalFetch; jest.restoreAllMocks();});

describe('meteorología bajo demanda',()=>{
  it('conserva 0 grados, filtra horas pasadas y reutiliza caché por coordenadas',async()=>{
    global.fetch=jest.fn().mockResolvedValue(respuesta);
    const punto={latitud:-8.38,longitud:-74.55};
    const valor=await pronostico(punto,señal());
    expect(valor.datos.current.temperature_2m).toBe(0);
    expect(horasFuturas(valor.datos)).toEqual([{fecha:'2026-12-05T16:00',indice:2}]);
    expect(await pronostico({...punto},señal())).toBe(valor);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch.mock.calls[0][0]).toContain('latitude=-8.38&longitude=-74.55');
  });

  it('entrega la última lectura guardada ante un fallo después de vencer el caché',async()=>{
    const ahora=Date.now();
    const reloj=jest.spyOn(Date,'now').mockReturnValue(ahora);
    global.fetch=jest.fn().mockResolvedValueOnce(respuesta).mockRejectedValueOnce(new Error('fuera de línea'));
    const punto={latitud:-8.39,longitud:-74.57};
    const anterior=await pronostico(punto,señal());
    reloj.mockReturnValue(ahora+16*60_000);
    expect(await pronostico(punto,señal())).toMatchObject({anterior:true,recibido:anterior.recibido});
  });

  it('cancela el transporte cuando se reemplaza la ubicación', async()=>{
    global.fetch=jest.fn((_,{signal})=>new Promise((_,reject)=>
      signal.addEventListener('abort',()=>reject(signal.reason),{once:true})));
    const controlador=new AbortController();
    const pendiente=pronostico({latitud:-8.37,longitud:-74.52},controlador.signal);
    controlador.abort();
    await expect(pendiente).rejects.toMatchObject({name:'AbortError'});
    expect(global.fetch.mock.calls[0][1].signal.aborted).toBe(true);
  });

  it('rechaza una respuesta sin estimaciones útiles',async()=>{
    global.fetch=jest.fn().mockResolvedValue({ok:true,json:async()=>({current:{time:'2026-12-05T15:00'}})});
    await expect(pronostico({latitud:-8.36,longitud:-74.88},señal())).rejects.toThrow('incompleta');
  });
});
