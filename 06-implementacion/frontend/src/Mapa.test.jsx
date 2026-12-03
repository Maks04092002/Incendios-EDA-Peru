import React from 'react';
import { describe, expect, it, jest } from '@jest/globals';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { events, map, Map as createMap } from '../test/maplibreMock.js';
import { TextDecoder, TextEncoder } from 'node:util';

globalThis.TextDecoder = TextDecoder;
globalThis.TextEncoder = TextEncoder;

const { default: Mapa } = await import('./Mapa.jsx');

describe('mapa de observaciones', () => {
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
});
