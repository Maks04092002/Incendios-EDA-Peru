import React from 'react';
import { beforeEach, expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen } from '@testing-library/react';
import BusquedaTerritorial from './BusquedaTerritorial.jsx';

beforeEach(() => { globalThis.fetch = jest.fn(); });

it('centra el mapa al ingresar coordenadas y rechaza valores fuera del mapa', () => {
  const seleccionar = jest.fn();
  render(<BusquedaTerritorial lista onSeleccionar={seleccionar}/>);
  const entrada = screen.getByLabelText('Ciudad, localidad o coordenadas');
  fireEvent.change(entrada, {target:{value:'-12.04318, -77.02824'}});
  fireEvent.click(screen.getByRole('button', {name:'Buscar'}));
  expect(seleccionar).toHaveBeenCalledWith(expect.objectContaining({latitud:-12.04318, longitud:-77.02824}));
  expect(screen.getByRole('status')).toHaveTextContent('Mapa centrado en Coordenadas.');

  fireEvent.change(entrada, {target:{value:'-90, -77'}});
  fireEvent.click(screen.getByRole('button', {name:'Buscar'}));
  expect(screen.getByRole('status')).toHaveTextContent('Coordenadas fuera del área representable.');
  expect(seleccionar).toHaveBeenCalledTimes(1);
  expect(fetch).not.toHaveBeenCalled();
});

it('permite seleccionar una localidad del índice peruano', async () => {
  fetch.mockResolvedValue({ok:true, json:async()=>({regiones:{PE:'Lima'}, lugares:[['Lima',-12.04,-77.03,'PE',100000,'PPLC']]})});
  const seleccionar = jest.fn();
  render(<BusquedaTerritorial lista onSeleccionar={seleccionar}/>);
  fireEvent.change(screen.getByLabelText('Ciudad, localidad o coordenadas'), {target:{value:'lima'}});
  fireEvent.click(screen.getByRole('button', {name:'Buscar'}));
  fireEvent.click(await screen.findByRole('button', {name:/Lima/}));
  expect(seleccionar).toHaveBeenCalledWith(expect.objectContaining({nombre:'Lima', region:'Lima', etiqueta:'Lima · Lima'}));
});
