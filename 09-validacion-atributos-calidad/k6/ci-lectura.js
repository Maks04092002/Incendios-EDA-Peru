// Lectura de 5.000 puntos sintéticos en el servicio efímero de CI.
import http from 'k6/http';
import { check, fail, sleep } from 'k6';

const base = __ENV.API_BASE_URL;
if (base !== 'http://127.0.0.1:8001') fail('Solo se permite la API aislada del runner CI');
const vus = Number(__ENV.SCENARIO_VUS);
if (![1, 10, 50].includes(vus)) fail('SCENARIO_VUS debe ser 1, 10 o 50');
if (!__ENV.TEST_ADMIN_PASSWORD) fail('Faltan credenciales de prueba');

export const options = {
  scenarios: { lectura_ci: { executor: 'constant-vus', vus, duration: '10s', gracefulStop: '10s' } },
  thresholds: {
    http_req_failed: ['rate<0.05'], checks: ['rate==1'],
    'http_req_duration{endpoint:puntos-calor}': ['p(95)<10000'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
};

export function setup() {
  const res = http.post(`${base}/api/auth/login`, JSON.stringify({
    usuario: __ENV.TEST_ADMIN_USER || 'admin', password: __ENV.TEST_ADMIN_PASSWORD,
  }), { headers: { 'Content-Type': 'application/json' } });
  if (res.status !== 200 || !res.json('access_token')) fail('Falló el acceso a la API de pruebas');
  return { token: res.json('access_token') };
}

export default function ({ token }) {
  const res = http.get(`${base}/api/puntos-calor?limite=100&offset=0`, {
    headers: { Authorization: `Bearer ${token}` }, tags: { endpoint: 'puntos-calor' },
  });
  check(res, {
    'puntos responde HTTP 200': r => r.status === 200,
    'página contiene 100 puntos': r => {
      try { return Array.isArray(r.json()) && r.json().length === 100; } catch (_) { return false; }
    },
  });
  sleep(0.5);
}
