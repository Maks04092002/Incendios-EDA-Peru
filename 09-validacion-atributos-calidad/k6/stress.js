import { login, consultarPuntos, esperarSegundos, nivelSolicitado } from './_common.js';

const target = nivelSolicitado(50);
// Progresión reversible. Iniciar con SCENARIO_VUS=50; aumentar solo tras revisar resultados y recursos.
export const options = {
  scenarios: {
    estres_progresivo: {
      executor: 'ramping-vus', startVUs: 1, gracefulRampDown: '15s',
      stages: [
        { duration: __ENV.K6_RAMP || '30s', target },
        { duration: __ENV.K6_HOLD || '30s', target },
        { duration: '15s', target: 0 },
      ],
    },
  },
  thresholds: { http_req_failed: ['rate<0.05'] },
};

export function setup() { return { token: login() }; }
export default function (data) { consultarPuntos(data.token); esperarSegundos(); }
