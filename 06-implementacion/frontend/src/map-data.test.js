import { describe, expect, it } from '@jest/globals';
import { COLORES, VACIO, geojson } from './map-data.js';

describe('transformación de observaciones a GeoJSON', () => {
  it('representa longitud como X y latitud como Y y asocia la evaluación', () => {
    const result = geojson(
      [{ id: 'p1', longitud: -74.2, latitud: -13.1, fuente: 'FIXTURE_DEMO', producto: 'VIIRS_DEMO', fecha: '2026-11-27T00:00:00Z', confianza: 'h', frp: 2 }],
      [{ punto_id: 'p1', nivel: 'ALTO' }]
    );
    expect(result.features).toHaveLength(1);
    expect(result.features[0].geometry.coordinates).toEqual([-74.2, -13.1]);
    expect(result.features[0].properties).toMatchObject({ nivel: 'ALTO', color: COLORES.ALTO, confianza: 'h', frp: 2 });
  });

  it('descarta coordenadas fuera de rango, NaN y valores no numéricos', () => {
    const result = geojson([
      { id: 'ok', longitud: 180, latitud: -90 },
      { id: 'lat', longitud: 0, latitud: 91 },
      { id: 'lon', longitud: -181, latitud: 0 },
      { id: 'nan', longitud: NaN, latitud: 0 },
      { id: 'str', longitud: '10', latitud: 0 }
    ]);
    expect(result.features.map(f => f.properties.id)).toEqual(['ok']);
  });

  it('marca observaciones sin evaluación como pendientes y usa valores seguros', () => {
    const [feature] = geojson([{ id: 'p2', longitud: -70, latitud: -10, producto: null }]).features;
    expect(feature.properties).toMatchObject({ nivel: 'PENDIENTE', color: COLORES.PENDIENTE, fuente: '—', fecha: '—', producto: '—', frp: 'Sin datos' });
  });

  it('distingue una evaluación sin nivel de una observación pendiente', () => {
    const points = [{ id: 'evaluado', longitud: -70, latitud: -10 }, { id: 'pendiente', longitud: -71, latitud: -11 }];
    const features = geojson(points, [{ punto_id: 'evaluado', nivel: null, estado: 'NO_EVALUADO' }]).features;
    expect(features[0].properties).toMatchObject({ nivel: 'NO_EVALUADO', color: COLORES.NO_EVALUADO });
    expect(features[1].properties).toMatchObject({ nivel: 'PENDIENTE', color: COLORES.PENDIENTE });
  });

  it('no genera elementos si no hay observaciones', () => {
    expect(geojson([], [])).toEqual(VACIO);
  });
});
