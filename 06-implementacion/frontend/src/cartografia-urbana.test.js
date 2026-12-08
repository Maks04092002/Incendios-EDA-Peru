import { describe, expect, it } from '@jest/globals';
import { interpretarCoordenadas, coincidenciasLugares } from './busqueda-territorial.js';
import { interpretarTileJSON, finPausaCuota, origenMapTilerPermitido } from './cartografia-urbana.js';

describe('búsqueda territorial',()=>{
  it('admite formatos de coordenadas y restringe al área de Web Mercator',()=>{
    expect(interpretarCoordenadas('−12.04, −77.05')).toMatchObject({latitud:-12.04,longitud:-77.05});
    expect(interpretarCoordenadas('-12,04; -77,05')).toMatchObject({latitud:-12.04,longitud:-77.05});
    expect(interpretarCoordenadas('-91.04, -77.05')).toEqual({invalida:true});
    expect(interpretarCoordenadas('Puerto Maldonado')).toBeNull();
  });

  it('prioriza una coincidencia exacta, capitales y población entre homónimos',()=>{
    const datos={regiones:{'05':'Ayacucho','16':'Loreto'},lugares:[
      ['Ayacucho',-6.1,-73.38,'16',200,'PPL'],
      ['Ayacucho',-13.16,-74.2,'05',140033,'PPLA'],
      ['Ayacucho Norte',-13.1,-74.2,'05',290000,'PPL'],
    ]};
    const lugares=coincidenciasLugares(datos,'AYÁCUCHO');
    expect(lugares.map(l=>l.latitud)).toEqual([-13.16,-6.1,-13.1]);
    expect(lugares[0].region).toBe('Ayacucho');
  });
});

describe('configuración del proveedor urbano',()=>{
  it('mantiene los límites anunciados por la matriz y atribuye el híbrido',()=>{
    const fuente=interpretarTileJSON({minzoom:0,maxzoom:20,tiles:['https://api.maptiler.com/maps/hybrid/256/{z}/{x}/{y}.jpg'],
      attribution:'<em>Crédito &amp; socios</em>'},'hibrido');
    expect(fuente).toMatchObject({minzoom:0,maxzoom:20,tileSize:256,scheme:'xyz'});
    expect(fuente.attribution).toContain('OpenStreetMap contributors');
    expect(fuente.attribution).toContain('Crédito &amp; socios');
    expect(fuente.attribution).not.toContain('<em>');
  });

  it('rechaza metadatos sin límites y plantillas ajenas al proveedor',()=>{
    expect(()=>interpretarTileJSON({tiles:['https://api.maptiler.com/{z}/{x}/{y}.jpg']},'urbano')).toThrow();
    expect(()=>interpretarTileJSON({maxzoom:20,tiles:['https://otro.example/{z}/{x}/{y}.jpg']},'urbano')).toThrow();
  });
});

describe('política para la entrega',()=>{
  it('permite solo loopback por defecto o el origen HTTPS configurado',()=>{
    expect(origenMapTilerPermitido(new URL('http://127.0.0.1:28711/'))).toBe(true);
    expect(origenMapTilerPermitido(new URL('https://rc3.example.invalid/'))).toBe(false);
    expect(origenMapTilerPermitido(new URL('https://rc3.example.invalid/'),'https://rc3.example.invalid')).toBe(true);
    expect(origenMapTilerPermitido(new URL('https://otra.example.invalid/'),'https://rc3.example.invalid')).toBe(false);
    expect(origenMapTilerPermitido(new URL('https://rc3.example.invalid/'),'https://rc3.example.invalid/path')).toBe(false);
  });

  it('respeta Retry-After en segundos o fecha y establece una pausa mínima',()=>{
    const ahora=Date.parse('2026-12-05T12:00:00Z');
    expect(finPausaCuota('120',ahora)).toBe(ahora+120_000);
    expect(finPausaCuota('Sat, 05 Dec 2026 12:02:00 GMT',ahora)).toBe(ahora+120_000);
    expect(finPausaCuota(null,ahora)).toBe(ahora+60_000);
  });
});
