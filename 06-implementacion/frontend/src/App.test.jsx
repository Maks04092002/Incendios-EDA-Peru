import React from 'react';
import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';

jest.unstable_mockModule('./Mapa.jsx', () => ({
  default: () => React.createElement('div', { 'data-testid': 'mapa-mock' }, 'Mapa de prueba')
}));
const { default: App } = await import('./App.jsx');

const fecha = new Date().toISOString();
const consultaSenamhi = '2026-12-04T08:16:44.000Z';
const point = { id: 'p1', latitud: -13.1, longitud: -74.2, fecha, fuente: 'SERFOR', original: { distrito: 'Pichigua', departamento: 'Cusco', fecha_precision: 'dia' } };
const alerta = { id: 'a1', punto_id: point.id, nivel: 'REVISAR', canal: 'PANEL', estado: 'PUBLICADA', fecha };
const vigilancia = {
  fuentes: {
    serfor: { estado: 'disponible', ultima_actualizacion: fecha },
    peligro: { estado: 'disponible', ultima_actualizacion: fecha, ultima_consulta: consultaSenamhi },
    nasa: { estado: 'sin_configurar' },
  },
  peligro: { fuente: 'SENAMHI', fecha, valido_hasta: new Date(Date.now() + 3600_000).toISOString(),
    limite_por_nivel: 12, zonas: [{ id: 'z1', nivel: 'extremo' }] },
};

function reply(data, status = 200) {
  return { ok: status >= 200 && status < 300, status, json: async () => data, blob: async () => new Blob() };
}

function fakeApi({ role = 'admin', loginStatus = 200, fuentes = vigilancia, points = [point], alerts = [alerta], userList = [{ usuario: 'admin', rol: 'admin', activo: true }, { usuario: 'analista', rol: 'analista', activo: true }] } = {}) {
  globalThis.fetch = jest.fn(async (url, options = {}) => {
    const path = new URL(url).pathname;
    if (path === '/api/auth/login') return reply(loginStatus === 200 ? { access_token: 'token-test', rol: role } : { detail: 'Credenciales inválidas' }, loginStatus);
    if (path === '/api/puntos-calor/exportar') return reply({});
    if (path === '/api/vigilancia') return reply(fuentes);
    if (path === '/api/puntos-calor') return reply(points);
    if (path === '/api/alertas') return reply(alerts);
    if (path === '/api/evaluaciones') return reply(points.map(p => ({ punto_id: p.id, nivel: 'ALTO' })));
    if (path === '/api/admin/usuarios' && options.method === 'POST') return reply({ usuario: 'nuevo' }, 201);
    if (path === '/api/admin/usuarios') return reply(userList);
    if (path.startsWith('/api/admin/usuarios/')) return reply({ actualizado: true });
    if (path === '/api/admin/auditoria') return reply([]);
    return reply({ detail: 'Not found' }, 404);
  });
}

async function ingresar(password = 'secreto-de-prueba') {
  fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: password } });
  fireEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }));
}

describe('monitoreo WebGIS', () => {
  beforeEach(() => { fakeApi(); });

  it('muestra observaciones, alertas y el estado del mapa después de iniciar sesión', async () => {
    render(<App />);
    await ingresar();
    expect(await screen.findByRole('heading', { name: 'Riesgo de incendios' })).toBeInTheDocument();
    expect(await screen.findByText('Por verificar')).toBeInTheDocument();
    expect(screen.getByText('Extremo')).toBeInTheDocument();
    expect(await screen.findByTestId('mapa-mock')).toBeInTheDocument();
    expect(screen.getByText('Sin configurar')).toBeInTheDocument();
    expect(screen.getByText('NASA FIRMS · Focos de calor')).toBeInTheDocument();
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/vigilancia'), expect.objectContaining({ headers: expect.objectContaining({ Authorization: 'Bearer token-test' }) })));
  });

  it('presenta el detalle de autenticación inválida', async () => {
    fakeApi({ loginStatus: 401 });
    render(<App />);
    await ingresar('incorrecta');
    expect(await screen.findByRole('alert')).toHaveTextContent('Credenciales inválidas');
  });

  it('muestra ausencia de datos y oculta operaciones administrativas al analista', async () => {
    fakeApi({ role: 'analista', points: [], alerts: [] });
    render(<App />);
    await ingresar();
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Riesgo de incendios' })).toBeInTheDocument());
    await waitFor(() => expect(screen.queryByText('Cargando…')).not.toBeInTheDocument());
    expect(await screen.findByText('No se encontraron focos para estos filtros.')).toBeInTheDocument();
    expect(screen.getByText('No hay avisos recientes para mostrar.')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Administración' })).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios'), expect.anything());
  });

  it('aplica filtros y permite desactivar la actualización automática', async () => {
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Riesgo de incendios' });
    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2026-11-27' } });
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => {
      const parsed = new URL(url);
      return parsed.pathname === '/api/puntos-calor' && parsed.searchParams.get('desde') === '2026-11-27T00:00:00-05:00';
    })).toBe(true));
    fireEvent.change(screen.getByLabelText('Hasta'), { target: { value: '2026-11-28' } });
    fireEvent.change(screen.getByLabelText('Fuente'), { target: { value: 'NASA_FIRMS' } });
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => {
      const parsed = new URL(url);
      return parsed.pathname === '/api/puntos-calor' && parsed.searchParams.get('fuente') === 'NASA_FIRMS';
    })).toBe(true));
    const auto = screen.getByLabelText('Refrescar vista cada 30 s');
    expect(auto).toBeChecked();
    fireEvent.click(auto);
    expect(auto).not.toBeChecked();
  });

  it('consulta el monitoreo sin operaciones de carga manual', async () => {
    render(<App />);
    await ingresar();
    const button = await screen.findByRole('button', { name: 'Actualizar vista' });
    await waitFor(() => expect(button).toBeEnabled());
    fireEvent.click(button);
    await waitFor(() => expect(button).toBeEnabled());
    expect(fetch.mock.calls.filter(([url]) => new URL(url).pathname === '/api/vigilancia')).toHaveLength(2);
    expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('/api/ingesta'), expect.anything());
  });

  it('oculta las áreas cuando vence el producto de SENAMHI', async () => {
    fakeApi({ fuentes: { ...vigilancia, peligro: { ...vigilancia.peligro, valido_hasta: '2020-01-01T00:00:00Z' } } });
    render(<App />);
    await ingresar();
    expect(await screen.findByText('Esperando el boletín vigente de SENAMHI.')).toBeInTheDocument();
    expect(screen.getByText('El panel no tiene un producto vigente de SENAMHI.')).toBeInTheDocument();
    const ultimaConsulta = screen.getByText(/Última consulta/).querySelector('time');
    expect(ultimaConsulta).toHaveAttribute('datetime', consultaSenamhi);
    expect(ultimaConsulta).toHaveTextContent('03:16');
    await screen.findByText('Por verificar');
    expect(screen.queryByText('Extremo')).not.toBeInTheDocument();
  });

  it('crea y actualiza usuarios, exporta CSV y cierra la sesión', async () => {
    const createUrl = jest.fn(() => 'blob:csv-test');
    const revokeUrl = jest.fn();
    const clickLink = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createUrl });
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: revokeUrl });
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Administración' });
    fireEvent.change(screen.getByLabelText('Nuevo usuario'), { target: { value: 'AnalistaDemo' } });
    fireEvent.change(screen.getByLabelText('Contraseña de prueba'), { target: { value: 'Prueba-123456' } });
    fireEvent.click(screen.getByRole('button', { name: 'Crear usuario' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios'), expect.objectContaining({ method: 'POST' })));
    fireEvent.click(screen.getByRole('button', { name: 'Desactivar' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios/analista'), expect.objectContaining({ method: 'PATCH' })));
    fireEvent.click(screen.getByRole('button', { name: 'Exportar CSV' }));
    await waitFor(() => expect(createUrl).toHaveBeenCalled());
    expect(clickLink).toHaveBeenCalled();
    expect(revokeUrl).toHaveBeenCalledWith('blob:csv-test');
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(await screen.findByRole('button', { name: 'Iniciar sesión' })).toBeInTheDocument();
    clickLink.mockRestore();
  });
});
