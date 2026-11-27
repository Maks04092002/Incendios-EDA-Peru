import http from 'k6/http';
import { check, fail, sleep } from 'k6';

export const baseUrl = (__ENV.API_BASE_URL || 'http://127.0.0.1:8001').replace(/\/$/, '');
export const username = __ENV.TEST_ADMIN_USER || 'admin';
export const password = __ENV.TEST_ADMIN_PASSWORD || '';

export function requireTestCredentials() {
  if (!password) {
    fail('Define TEST_ADMIN_PASSWORD para ejecutar lecturas protegidas en el entorno de pruebas.');
  }
}

export function login() {
  requireTestCredentials();
  const response = http.post(`${baseUrl}/api/auth/login`, JSON.stringify({ usuario: username, password }), {
    headers: { 'Content-Type': 'application/json' },
    tags: { endpoint: 'login' },
  });
  if (!check(response, { 'login HTTP 200': (r) => r.status === 200 })) {
    fail(`No fue posible iniciar sesión: HTTP ${response.status}`);
  }
  const body = response.json();
  if (!body.access_token) fail('La respuesta de login no contiene access_token.');
  return body.access_token;
}

export function authHeaders(token) {
  return { headers: { Authorization: `Bearer ${token}` }, tags: { endpoint: 'puntos-calor' } };
}

export function consultarPuntos(token) {
  const response = http.get(`${baseUrl}/api/puntos-calor?limite=100&offset=0`, authHeaders(token));
  check(response, {
    'puntos HTTP 200': (r) => r.status === 200,
    'puntos devuelve JSON': (r) => (r.headers['Content-Type'] || '').includes('application/json'),
  });
  return response;
}

export function esperarSegundos() {
  sleep(Number(__ENV.THINK_TIME_SECONDS || 0.2));
}

export function health() {
  const response = http.get(`${baseUrl}/api/health`, { tags: { endpoint: 'health' } });
  check(response, { 'health HTTP 200': (r) => r.status === 200 });
  return response;
}

// Solo permite progresiones explicitadas en los escenarios del Sprint 1.
export const nivelesPermitidos = [1, 10, 50, 100, 200, 500, 1000, 2000];
export function nivelSolicitado(predeterminado = 1) {
  // No usar K6_VUS/K6_DURATION: k6 reserva esos nombres y puede sustituir
  // la configuración de escenarios declarada por el guion.
  const value = Number(__ENV.SCENARIO_VUS || predeterminado);
  if (!nivelesPermitidos.includes(value)) {
    fail(`SCENARIO_VUS debe ser uno de: ${nivelesPermitidos.join(', ')}.`);
  }
  return value;
}
