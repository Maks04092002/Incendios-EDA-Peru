import { jest } from '@jest/globals';

export const events = {};
export const map = {
  on: jest.fn((event, ...args) => { if (typeof args[0] === 'function') events[event] = args[0]; }),
  addControl: jest.fn(), addSource: jest.fn(), addLayer: jest.fn(),
  getSource: jest.fn(() => ({ setData: jest.fn(), setTiles:jest.fn(), setClusterOptions:jest.fn() })),
  setLayoutProperty: jest.fn(), setFilter:jest.fn(), fitBounds: jest.fn(), remove: jest.fn()
};
export const setWorkerUrl = jest.fn();
export const Map = jest.fn(() => map);
export const NavigationControl = jest.fn();
export const FullscreenControl = jest.fn();
export const ScaleControl = jest.fn();
