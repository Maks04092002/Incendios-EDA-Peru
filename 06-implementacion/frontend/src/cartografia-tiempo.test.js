import { afterEach, describe, expect, it, jest } from '@jest/globals';
import { fuenteTemporal } from './cartografia-tiempo.js';

const anterior = global.fetch;
afterEach(()=>{global.fetch=anterior; jest.restoreAllMocks();});

describe('catálogo temporal GIBS',()=>{
  it('elige una fecha válida del proveedor y reutiliza su catálogo para el día',async()=>{
    jest.spyOn(Date,'now').mockReturnValue(Date.parse('2026-12-05T18:00:00Z'));
    global.fetch=jest.fn().mockResolvedValue({ok:true,text:async()=>'<Domains><DimensionDomain><Domain>2026-11-28/2026-12-03/P1D,2026-12-04,2026-12-05</Domain></DimensionDomain></Domains>'});
    const signal=new AbortController().signal;
    const capa=await fuenteTemporal('viirs',signal);
    expect(capa.fecha).toBe('2026-12-04');
    expect(capa.fuente).toMatchObject({tileSize:256,maxzoom:9});
    expect(capa.fuente.tiles[0]).toContain('/2026-12-04/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpeg');
    expect(global.fetch.mock.calls[0][0]).toContain('/2026-11-28--2026-12-04.xml');
    await fuenteTemporal('viirs',signal);
    expect(global.fetch).toHaveBeenCalledTimes(1);
  });

  it('identifica explícitamente una ventana sin datos',async()=>{
    jest.spyOn(Date,'now').mockReturnValue(Date.parse('2026-12-05T18:00:00Z'));
    global.fetch=jest.fn().mockResolvedValue({ok:true,text:async()=>'<Domains><DimensionDomain><Domain/></DimensionDomain></Domains>'});
    await expect(fuenteTemporal('lluvia',new AbortController().signal)).rejects.toThrow('Sin cobertura temporal');
  });
});
