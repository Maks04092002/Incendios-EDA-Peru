import { health, login, consultarPuntos, esperarSegundos } from './_common.js';

// Nivel ejecutable por defecto: 1 VU durante 20 s. No publica eventos ni llama a terceros.
export const options = {
  scenarios: {
    smoke_read: { executor: 'constant-vus', vus: 1, duration: __ENV.SCENARIO_DURATION || '20s', gracefulStop: '5s' },
  },
  thresholds: {
    http_req_failed: ['rate==0'],
    'http_req_duration{endpoint:health}': ['p(95)<1000'],
    'http_req_duration{endpoint:puntos-calor}': ['p(95)<2000'],
  },
};

export function setup() {
  health();
  return { token: login() };
}

export default function (data) {
  consultarPuntos(data.token);
  esperarSegundos();
}
