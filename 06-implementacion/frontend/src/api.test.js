import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { api, json } from './api.js';

function respuesta(payload, status = 200, contentType = 'application/json') {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => contentType },
    json: async () => payload
  };
}

describe('cliente REST', () => {
  beforeEach(() => { globalThis.fetch = jest.fn(); });

  it('envía bearer y conserva las cabeceras de la llamada', async () => {
    fetch.mockResolvedValue(respuesta({ ok: true }));
    await api('/api/puntos-calor', 'jwt-de-prueba', { headers: { 'X-Request-ID': 'abc' } });
    expect(fetch).toHaveBeenCalledWith('http://127.0.0.1:8001/api/puntos-calor', {
      headers: { 'X-Request-ID': 'abc', Authorization: 'Bearer jwt-de-prueba' }
    });
  });

  it('configura Content-Type cuando envía JSON', async () => {
    fetch.mockResolvedValue(respuesta({ access_token: 't' }));
    await json('/api/auth/login', '', { method: 'POST', body: '{"usuario":"admin"}' });
    expect(fetch.mock.calls[0][1].headers['Content-Type']).toBe('application/json');
    expect(fetch.mock.calls[0][1].headers.Authorization).toBeUndefined();
  });

  it('conserva el detalle y el código de error REST', async () => {
    fetch.mockResolvedValue(respuesta({ detail: 'No autorizado' }, 401));
    await expect(api('/api/puntos-calor', 'inválido')).rejects.toMatchObject({ message: 'No autorizado', status: 401 });
  });

  it('usa un error HTTP legible cuando el cuerpo no es JSON', async () => {
    fetch.mockResolvedValue({ ...respuesta({}, 503, 'text/plain'), json: async () => { throw new SyntaxError(); } });
    await expect(api('/api/health')).rejects.toMatchObject({ message: 'Solicitud fallida (HTTP 503)', status: 503 });
  });

  it('propaga una falla de red', async () => {
    fetch.mockRejectedValue(new TypeError('offline'));
    await expect(api('/api/health')).rejects.toThrow('offline');
  });
});
