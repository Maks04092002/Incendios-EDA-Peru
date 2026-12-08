import React from 'react';
import { expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen } from '@testing-library/react';
import Meteorologia from './Meteorologia.jsx';

it('muestra el error del proveedor y permite reintentar la consulta', async () => {
  globalThis.fetch = jest.fn()
    .mockResolvedValueOnce({ok:false, status:503})
    .mockResolvedValueOnce({ok:true, json:async()=>({
      current:{time:'2026-12-08T12:00',temperature_2m:22,wind_speed_10m:8,wind_direction_10m:90},
      current_units:{temperature_2m:'°C',wind_speed_10m:'km/h',wind_direction_10m:'°'},
    })});
  render(<Meteorologia ubicacion={{latitud:-13.18,longitud:-74.21}}/>);
  expect(await screen.findByText(/Meteorología no disponible/)).toHaveTextContent('HTTP 503');
  fireEvent.click(screen.getByRole('button', {name:'Reintentar meteorología'}));
  expect(await screen.findByText('22 °C')).toBeInTheDocument();
  expect(screen.getByText(/8 km\/h/)).toHaveTextContent('E 90 °');
  expect(screen.queryByText(/Meteorología no disponible/)).not.toBeInTheDocument();
});
