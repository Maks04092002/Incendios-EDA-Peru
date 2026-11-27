import { health, login, consultarPuntos, esperarSegundos } from './_common.js';

// Observa únicamente API local. La interrupción controlada debe realizarse manualmente
// sobre una instancia aislada y nunca sobre servicios de otro proyecto.
export const options = {
  scenarios: {
    observar_recuperacion: { executor: 'constant-vus', vus: 1, duration: __ENV.SCENARIO_DURATION || '2m', gracefulStop: '10s' },
  },
  thresholds: { http_req_failed: ['rate<0.20'] },
};

export function setup() { health(); return { token: login() }; }
export default function (data) { health(); consultarPuntos(data.token); esperarSegundos(); }
