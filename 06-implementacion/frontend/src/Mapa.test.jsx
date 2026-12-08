import React from 'react';
import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { events, map, Map as createMap } from '../test/maplibreMock.js';
import { TextDecoder, TextEncoder } from 'node:util';

globalThis.TextDecoder = TextDecoder;
globalThis.TextEncoder = TextEncoder;

const { default: Mapa } = await import('./Mapa.jsx');

describe('mapa de observaciones', () => {
  beforeEach(() => jest.clearAllMocks());

  it('inicializa MapLibre con ambas capas base y permite cambiar de vista', () => {
    const { unmount } = render(<Mapa puntos={[]} evaluaciones={[]} />);
    expect(createMap).toHaveBeenCalledTimes(1);
    const config = createMap.mock.calls[0][0];
    expect(config.style.version).toBe(8);
    expect(config.style.sources).toHaveProperty('satelite');
    expect(config.style.sources).toHaveProperty('calles');
    expect(screen.queryByText(/MapLibre no pudo iniciarse/)).not.toBeInTheDocument();
    act(() => events.load());
    expect(map.addLayer).toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Calles' }));
    expect(map.setLayoutProperty).toHaveBeenCalledWith('base-calles', 'visibility', 'visible');
    unmount();
    expect(map.remove).toHaveBeenCalled();
  });

  it('superpone polígonos de peligro y permite ocultarlos sin ocultar los puntos de calor', () => {
    const geometria = { type: 'Polygon', coordinates: [[[-75, -13], [-74, -13], [-74, -12], [-75, -13]]] };
    const zonas = [{ id: 'area', nombre: 'Área de prueba', latitud: -12.75, longitud: -74.35, nivel: 'alto', rango: '90 - 97', geometria }];
    const puntos = [{ id: 'foco', latitud: -12.7, longitud: -74.3, fuente: 'SERFOR' }];
    const { rerender } = render(<Mapa puntos={puntos} zonas={zonas} />);
    act(() => events.load());
    expect(map.addSource).toHaveBeenCalledWith('peligro', expect.objectContaining({type:'geojson'}));
    expect(screen.getByText('Peligro meteorológico (FWI)')).toBeInTheDocument();
    expect(screen.getByText('Foco satelital')).toBeInTheDocument();

    rerender(<Mapa puntos={puntos} zonas={zonas} verPeligro={false} />);
    expect(map.setLayoutProperty).toHaveBeenCalledWith('peligro-area', 'visibility', 'none');
    expect(map.setLayoutProperty).toHaveBeenCalledWith('puntos', 'visibility', 'visible');
    expect(screen.queryByText('Peligro meteorológico (FWI)')).not.toBeInTheDocument();
  });

  it('mantiene la vista satelital cuando falla solo Landsat y conserva el inspector de capas', () => {
    render(<Mapa puntos={[]} verAlertas />);
    const config = createMap.mock.calls[0][0];
    expect(config.style.sources.satelite).toMatchObject({tileSize:256, minzoom:0, maxzoom:8});
    expect(config.style.sources.landsat).toMatchObject({tileSize:256, minzoom:9, maxzoom:12});
    act(() => events.load());
    act(() => events.error({sourceId:'landsat',error:{status:503}}));
    expect(screen.getByRole('status')).toHaveTextContent('Landsat WELD no disponible');
    expect(screen.getByText(/Base activa · Landsat histórico/)).toBeInTheDocument();
    expect(map.setLayoutProperty).toHaveBeenCalledWith('base-landsat','visibility','none');
    expect(map.setLayoutProperty).toHaveBeenCalledWith('base-satelite','visibility','visible');
    expect(map.setLayoutProperty).toHaveBeenCalledWith('revision','visibility','visible');
    fireEvent.click(screen.getByRole('button',{name:'Reintentar mapa base'}));
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('ignora las cancelaciones de teselas provocadas por la navegación', () => {
    render(<Mapa puntos={[]} />);
    act(() => events.load());
    act(() => events.error({sourceId:'satelite',error:{name:'AbortError'}}));
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(screen.getByText(/Base activa · Landsat histórico/)).toBeInTheDocument();
  });

  it('degrada una base 403 al contorno local sin ocultar capas temáticas', () => {
    render(<Mapa puntos={[]} verAlertas />);
    act(()=>events.load());
    fireEvent.click(screen.getByRole('button',{name:'Calles'}));
    act(()=>events.error({sourceId:'calles',error:{status:403}}));
    expect(screen.getByRole('status')).toHaveTextContent('HTTP 403');
    expect(screen.getByText(/Base activa · Contorno local/)).toBeInTheDocument();
    expect(map.setLayoutProperty).toHaveBeenCalledWith('base-calles','visibility','none');
    expect(map.setLayoutProperty).toHaveBeenCalledWith('revision','visibility','visible');
  });
});
