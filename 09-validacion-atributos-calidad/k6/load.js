import { login, consultarPuntos, esperarSegundos, nivelSolicitado } from './_common.js';

const vus = nivelSolicitado(10);
// El máximo debe elegirse de forma explícita con SCENARIO_VUS; por defecto no supera 10 VUs.
export const options = {
  scenarios: {
    carga_lectura: { executor: 'constant-vus', vus, duration: __ENV.SCENARIO_DURATION || '1m', gracefulStop: '10s' },
  },
  thresholds: { http_req_failed: ['rate<0.01'] },
};

export function setup() { return { token: login() }; }
export default function (data) { consultarPuntos(data.token); esperarSegundos(); }
