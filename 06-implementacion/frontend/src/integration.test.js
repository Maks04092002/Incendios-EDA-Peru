/** @jest-environment node */
import { beforeAll, describe, expect, it, jest } from '@jest/globals';

const base = process.env.API_BASE_URL;
const run = base ? describe : describe.skip;
jest.setTimeout(30_000);

async function json(path, token, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body) headers['Content-Type'] = 'application/json';
  return fetch(`${base}${path}`, { ...options, headers });
}

run('contratos REST FastAPI (solo entorno de prueba aislado)', () => {
  let token;
  let health;

  beforeAll(async () => {
    const h = await fetch(`${base}/api/health`);
    expect(h.status).toBe(200);
    health = await h.json();
    const login = await json('/api/auth/login', '', {
      method: 'POST',
      body: JSON.stringify({ usuario: process.env.TEST_ADMIN_USER || 'admin', password: process.env.TEST_ADMIN_PASSWORD || '' })
    });
    expect(login.status).toBe(200);
    token = (await login.json()).access_token;
  });

  it('publica OpenAPI y Swagger con los endpoints implementados', async () => {
    const schema = await (await fetch(`${base}/openapi.json`)).json();
    expect(schema.paths).toHaveProperty('/api/health');
    expect(schema.paths).toHaveProperty('/api/ingesta');
    expect(schema.paths).toHaveProperty('/api/vigilancia');
    expect(schema.paths).toHaveProperty('/api/puntos-calor/exportar');
    expect((await fetch(`${base}/docs`)).status).toBe(200);
  });

  it('rechaza acceso sin token, con JWT inválido y credenciales erróneas', async () => {
    expect((await fetch(`${base}/api/puntos-calor`)).status).toBe(401);
    expect((await json('/api/puntos-calor', 'token-invalido')).status).toBe(401);
    const bad = await json('/api/auth/login', '', { method: 'POST', body: JSON.stringify({ usuario: 'admin', password: 'incorrecta' }) });
    expect(bad.status).toBe(401);
  });

  it('aplica el control por rol de las operaciones administrativas', async () => {
    const username = `jest_${Date.now()}`;
    const created = await json('/api/admin/usuarios', token, {
      method: 'POST', body: JSON.stringify({ usuario: username, password: 'Prueba-Jest-2026', rol: 'analista' })
    });
    expect(created.status).toBe(201);
    const login = await json('/api/auth/login', '', { method: 'POST', body: JSON.stringify({ usuario: username, password: 'Prueba-Jest-2026' }) });
    expect(login.status).toBe(200);
    const analyst = (await login.json()).access_token;
    const forbidden = await json('/api/admin/configuracion', analyst, { method: 'PATCH', body: JSON.stringify({ alertas_demo: true }) });
    expect(forbidden.status).toBe(403);
  });

  it('ingesta demo persiste y consulta puntos, evaluaciones y alertas en la base de pruebas', async () => {
    const config = await json('/api/admin/configuracion', token, { method: 'PATCH', body: JSON.stringify({ alertas_demo: true }) });
    expect(config.status).toBe(200);
    const ingestion = await json('/api/ingesta', token, { method: 'POST', body: JSON.stringify({ fuente: 'demo', dias: 1 }) });
    expect(ingestion.status).toBe(202);
    expect(await ingestion.json()).toMatchObject({ publicados: 4, rechazados: 1 });
    const repeated = await json('/api/ingesta', token, { method: 'POST', body: JSON.stringify({ fuente: 'demo', dias: 1 }) });
    expect(repeated.status).toBe(202);

    let points = [];
    let evaluations = [];
    let alerts = [];
    for (let i = 0; i < 30; i += 1) {
      points = await (await json('/api/puntos-calor?fuente=FIXTURE_DEMO&limite=100', token)).json();
      const params = new URLSearchParams({ limite: '500' });
      points.forEach(point => params.append('punto_ids', point.id));
      evaluations = points.length ? await (await json('/api/evaluaciones?' + params, token)).json() : [];
      alerts = (await (await json('/api/alertas?limite=500', token)).json()).filter(alert => alert.canal === 'SIMULADO');
      if (points.length === 4 && evaluations.length === 4 && alerts.length >= 1) break;
      await new Promise(resolve => setTimeout(resolve, 150));
    }
    expect(points).toHaveLength(4);
    expect(evaluations).toHaveLength(4);
    expect(alerts.length).toBeGreaterThanOrEqual(1);
    const exportResponse = await json('/api/puntos-calor/exportar?fuente=FIXTURE_DEMO', token);
    expect(exportResponse.status).toBe(200);
    expect((await exportResponse.text()).split(/\r?\n/).filter(Boolean)).toHaveLength(5);
  });

  it('valida filtros y límites de paginación', async () => {
    expect((await json('/api/puntos-calor?limite=0', token)).status).toBe(422);
    expect((await json('/api/puntos-calor?sur=1&norte=-1', token)).status).toBe(422);
    expect((await json('/api/puntos-calor/desconocido', token)).status).toBe(404);
  });

  it('declara el modo real del caché sin afectar la salud de PostgreSQL', async () => {
    expect(health).toMatchObject({ estado: 'ok', almacenamiento: 'postgresql-postgis' });
    expect(typeof health.cache_configurada).toBe('boolean');
  });
});
