import { ApplicationConfig, InjectionToken } from '@angular/core';
import { crearDemo } from './infraestructura/composicion-demo';
export const DEMO = new InjectionToken<ReturnType<typeof crearDemo>>('DEMO_INCENDIOS');
export const appConfig: ApplicationConfig = { providers: [{ provide: DEMO, useFactory: crearDemo }] };
