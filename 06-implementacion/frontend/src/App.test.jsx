import React from 'react';
import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';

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

function fakeApi({ role = 'admin', loginStatus = 200, fuentes = vigilancia, points = [point], alerts = [alerta], evaluaciones = points.map(p => ({ punto_id: p.id, nivel: 'ALTO' })), userList = [{ usuario: 'admin', rol: 'admin', activo: true }, { usuario: 'analista', rol: 'analista', activo: true }] } = {}) {
  globalThis.fetch = jest.fn(async (url, options = {}) => {
    const path = new URL(url).pathname;
    if (path === '/api/auth/login') return reply(loginStatus === 200 ? { access_token: 'token-test', rol: role } : { detail: 'Credenciales inválidas' }, loginStatus);
    if (path === '/api/puntos-calor/exportar') return reply({});
    if (path === '/api/vigilancia') return reply(fuentes);
    if (path === '/api/puntos-calor') return reply(points);
    if (path === '/api/alertas') return reply(alerts);
    if (path === '/api/evaluaciones') return reply(evaluaciones);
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

function ir(seccion) {
  history.replaceState(null, '', '#'+seccion);
  fireEvent(window, new Event('hashchange'));
}

describe('monitoreo WebGIS', () => {
  beforeEach(() => { history.replaceState(null, '', '/'); fakeApi(); });

  it('muestra observaciones, alertas y el estado del mapa después de iniciar sesión', async () => {
    render(<App />);
    await ingresar();
    expect(await screen.findByRole('heading', { name: 'Vigilancia geoespacial' })).toBeInTheDocument();
    expect(await screen.findByText('Extremo')).toBeInTheDocument();
    expect(await screen.findByTestId('mapa-mock')).toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('/api/evaluaciones'),expect.anything());
    expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('/api/admin/'),expect.anything());
    ir('fuentes');
    expect(await screen.findByText('Sin configurar')).toBeInTheDocument();
    expect(screen.getByText('NASA FIRMS · Focos de calor')).toBeInTheDocument();
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/vigilancia'), expect.objectContaining({ headers: expect.objectContaining({ Authorization: 'Bearer token-test' }) })));
  });

  it.each([
    [{ estado: 'COINCIDE', areas: [{ codigo: 'P-1', nombre: 'Reserva de prueba', categoria: 'Reserva', posicion: 'LIMITE' }],
      fuente: 'Fuente de prueba', alcance: 'Nacional', fecha_corte: null, fecha_descarga: '2026-12-07' },
    'Reserva de prueba (P-1) · Reserva · En el límite'],
    [{ estado: 'SIN_COINCIDENCIA', areas: [], fuente: 'Fuente de prueba', alcance: 'Nacional',
      fecha_corte: null, fecha_descarga: '2026-12-07' }, 'Sin coincidencias en la cobertura consultada.'],
    [{ estado: 'SIN_DATOS', areas: [] }, 'Sin contexto de áreas naturales protegidas para esta evaluación.'],
  ])('distingue estados de ANP en el inspector', async (anp, mensaje) => {
    fakeApi({ role: 'analista', evaluaciones: [{ id: 'e1', punto_id: point.id, estado: 'NO_EVALUADO',
      version_regla: 'serfor-revision-1', contexto: { anp } }] });
    render(<App />);
    await ingresar();
    const indice=await screen.findByText(/Seleccionar desde la lista/);
    indice.parentElement.open=true;
    fireEvent.click(await screen.findByRole('button', { name: /Pichigua/ }));
    expect(await screen.findByText(mensaje)).toBeInTheDocument();
    expect(screen.getByText('Sin valoración de riesgo')).toBeInTheDocument();
  });
  it('presenta el detalle de autenticación inválida', async () => {
    fakeApi({ loginStatus: 401 });
    render(<App />);
    await ingresar('incorrecta');
    expect(await screen.findByRole('alert')).toHaveTextContent('Credenciales inválidas');
  });

  it('explica cómo recuperar el acceso sin prometer un correo no configurado', () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' }));
    expect(screen.getByRole('status')).toHaveTextContent('Solicita al administrador del sistema');
    expect(screen.getByRole('button', { name: 'Ocultar ayuda' })).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Ocultar ayuda' }));
    expect(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' })).toHaveAttribute('aria-expanded', 'false');
  });

  it('muestra ausencia de datos y oculta operaciones administrativas al analista', async () => {
    fakeApi({ role: 'analista', points: [], alerts: [] });
    render(<App />);
    await ingresar();
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Vigilancia geoespacial' })).toBeInTheDocument());
    expect(await screen.findByText('No se encontraron focos para estos filtros.')).toBeInTheDocument();
    ir('alertas');
    expect(await screen.findByText('No hay avisos para mostrar.')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Administración' })).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios'), expect.anything());
  });

  it('explica la ausencia de focos cuando no hay fuentes automáticas activas', async () => {
    fakeApi({ role: 'analista', points: [], alerts: [], fuentes: { fuentes: {
      serfor: { estado: 'deshabilitada' }, nasa: { estado: 'sin_configurar' },
      peligro: { estado: 'deshabilitada' },
    }, peligro: null } });
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Vigilancia geoespacial' });
    fireEvent.change(screen.getByLabelText('Fuente'), { target: { value: '' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar filtros' }));
    expect(await screen.findByText('No hay fuentes de focos activas en esta instancia. Revisa el estado de las fuentes.')).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Estado de fuentes externas' })).toHaveTextContent('SERFOR: Desactivada');
    expect(screen.getByRole('group', { name: 'Estado de fuentes externas' })).toHaveTextContent('NASA FIRMS: Sin configurar');
    expect(screen.getByRole('link', { name: 'Ver detalles' })).toHaveAttribute('href', '#fuentes');
  });

  it('aplica filtros y permite desactivar la actualización automática', async () => {
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Vigilancia geoespacial' });
    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2026-11-27' } });
    fireEvent.click(screen.getByRole('button',{name:'Aplicar filtros'}));
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => {
      const parsed = new URL(url);
      return parsed.pathname === '/api/puntos-calor' && parsed.searchParams.get('desde') === '2026-11-27T00:00:00-05:00';
    })).toBe(true));
    fireEvent.change(screen.getByLabelText('Hasta'), { target: { value: '2026-11-28' } });
    fireEvent.change(screen.getByLabelText('Fuente'), { target: { value: 'NASA_FIRMS' } });
    fireEvent.click(screen.getByRole('button',{name:'Aplicar filtros'}));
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
    expect(await screen.findByText('El panel no tiene un producto vigente de SENAMHI.')).toBeInTheDocument();
    ir('fuentes');
    expect(await screen.findByText('Esperando el boletín vigente de SENAMHI.')).toBeInTheDocument();
    const ultimaConsulta = screen.getByText(/Última consulta/).querySelector('time');
    expect(ultimaConsulta).toHaveAttribute('datetime', consultaSenamhi);
    expect(ultimaConsulta).toHaveTextContent('03:16');
    expect(screen.queryByText('Extremo')).not.toBeInTheDocument();
  });

  it('distingue un boletín SENAMHI pendiente de un error de consulta', async () => {
    fakeApi({ fuentes: {
      fuentes: { ...vigilancia.fuentes, peligro: {
        estado: 'pendiente', ultima_consulta: consultaSenamhi, ultima_actualizacion: null,
      } }, peligro: null,
    } });
    render(<App />);
    await ingresar();
    expect(await screen.findByText('Esperando el boletín vigente de SENAMHI.')).toBeInTheDocument();
    ir('fuentes');
    expect(await screen.findByText('Esperando boletín vigente')).toBeInTheDocument();
    expect(screen.getByText(/Última consulta/).querySelector('time'))
      .toHaveAttribute('datetime', consultaSenamhi);
  });

  it('crea y actualiza usuarios, exporta CSV y cierra la sesión', async () => {
    const createUrl = jest.fn(() => 'blob:csv-test');
    const revokeUrl = jest.fn();
    const clickLink = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createUrl });
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: revokeUrl });
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Vigilancia geoespacial' });
    ir('administracion');
    await screen.findByRole('heading', { name: 'Administración' });
    fireEvent.change(await screen.findByLabelText('Nuevo usuario'), { target: { value: 'AnalistaDemo' } });
    fireEvent.change(screen.getByLabelText('Contraseña inicial'), { target: { value: 'Prueba-123456' } });
    fireEvent.click(screen.getByRole('button', { name: 'Crear usuario' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios'), expect.objectContaining({ method: 'POST' })));
    fireEvent.click(await screen.findByRole('button', { name: 'Desactivar' }));
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar operación' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/usuarios/analista'), expect.objectContaining({ method: 'PATCH' })));
    ir('registro');
    fireEvent.click(await screen.findByRole('button', { name: 'Exportar CSV para Excel' }));
    await waitFor(() => expect(createUrl).toHaveBeenCalled());
    expect(clickLink).toHaveBeenCalled();
    await waitFor(()=>expect(revokeUrl).toHaveBeenCalledWith('blob:csv-test'));
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(await screen.findByRole('button', { name: 'Iniciar sesión' })).toBeInTheDocument();
    clickLink.mockRestore();
  });

  it('permite al administrador restablecer una clave y valida la confirmación', async () => {
    render(<App />);
    await ingresar();
    await screen.findByRole('heading', { name: 'Vigilancia geoespacial' });
    ir('administracion');
    await screen.findByRole('heading', { name: 'Administración' });
    const fila = await screen.findByRole('row', { name: /analista/ });
    fireEvent.click(within(fila).getByRole('button', { name: 'Restablecer contraseña' }));
    fireEvent.change(screen.getByLabelText('Nueva contraseña'), { target: { value: 'Nueva-12345678' } });
    fireEvent.change(screen.getByLabelText('Confirmar nueva contraseña'), { target: { value: 'Otra-12345678' } });
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar restablecimiento' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Las contraseñas no coinciden.');
    expect(fetch.mock.calls.some(([url]) => new URL(url).pathname.endsWith('/restablecer-clave'))).toBe(false);

    fireEvent.change(screen.getByLabelText('Confirmar nueva contraseña'), { target: { value: 'Nueva-12345678' } });
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar restablecimiento' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/admin/usuarios/analista/restablecer-clave'),
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ password: 'Nueva-12345678' }) })
    ));
    expect(await screen.findByText('Contraseña de analista restablecida. Se revocaron sus sesiones anteriores.')).toBeInTheDocument();
  });

  it('limpia el periodo al elegir el historial, cancela la consulta anterior y conserva las evaluaciones a demanda', async () => {
    render(<App />);
    await ingresar();
    const fuente = await screen.findByLabelText('Fuente');
    await waitFor(()=>expect(fetch.mock.calls.some(([url])=>url.includes('/api/puntos-calor?'))).toBe(true));
    const inicial = fetch.mock.calls.find(([url])=>url.includes('/api/puntos-calor?'))[1].signal;
    fireEvent.change(fuente,{target:{value:'FIXTURE_DEMO'}});
    expect(screen.getByLabelText('Desde')).toHaveValue('');
    expect(screen.getByLabelText('Hasta')).toHaveValue('');
    fireEvent.click(screen.getByRole('button',{name:'Aplicar filtros'}));
    await waitFor(()=>expect(fetch.mock.calls.some(([url])=>url.includes('fuente=FIXTURE_DEMO')&&!url.includes('desde='))).toBe(true));
    expect(inicial.aborted).toBe(true);
    ir('registro');
    fireEvent.click(await screen.findByRole('button',{name:'Evaluaciones experimentales'}));
    await waitFor(()=>expect(fetch.mock.calls.some(([url])=>url.includes('/api/evaluaciones?')&&url.includes('punto_ids=p1'))).toBe(true));
  });
});
