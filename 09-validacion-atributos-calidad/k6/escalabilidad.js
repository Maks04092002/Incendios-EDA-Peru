import { login, consultarPuntos, esperarSegundos, nivelSolicitado } from './_common.js';

const target = nivelSolicitado(1);
// Configurable para 1, 10, 50, 100, 200, 500, 1000 y 2000 VUs. El entorno local debe escalar por etapas.
export const options = {
  scenarios: {
    escala_lecturas: { executor: 'constant-vus', vus: target, duration: __ENV.SCENARIO_DURATION || '1m', gracefulStop: '15s' },
  },
  thresholds: { http_req_failed: ['rate<0.02'] },
};

export function setup() { return { token: login() }; }
export default function (data) { consultarPuntos(data.token); esperarSegundos(); }
