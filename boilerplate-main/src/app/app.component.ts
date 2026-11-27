import { Component, inject } from '@angular/core';
import { DEMO } from './app.config';
import { PuntoCalor } from './dominio/modelos/punto-calor.modelo';
import { EvaluacionRiesgo } from './dominio/modelos/evaluacion-riesgo.modelo';
import { Alerta } from './dominio/modelos/alerta.modelo';
import { ALCANCE_ADMINISTRACION } from './aplicacion/administracion/alcance-administracion';
import { MonitoreoComponent } from './presentacion/monitoreo/monitoreo.component';
import { AlertasComponent } from './presentacion/alertas/alertas.component';
@Component({ selector: 'app-root', standalone: true, imports: [MonitoreoComponent, AlertasComponent], template: `
<main><header><small>SPRINT 1 · ESQUELETO ARQUITECTÓNICO</small><h1>Incendios EDA Perú</h1>
<p>Monitoreo de puntos de calor satelitales · Prototipo local con datos ficticios</p></header>
<section><h2>M1 · Datos satelitales</h2><p>Fuente simulada, sin conexión a NASA FIRMS.</p>
<button type="button" (click)="cargar()" [disabled]="ocupado">Cargar ejemplo local</button>
<p role="status">{{estado}}</p></section>
<app-monitoreo [puntos]="puntos" [evaluaciones]="evaluaciones" />
<app-alertas [alertas]="alertas" />
<section><h2>M6 · Administración</h2><p>{{administracion}}</p></section></main>` })
export class AppComponent {
  private readonly demo = inject(DEMO);
  readonly administracion = ALCANCE_ADMINISTRACION;
  puntos: readonly PuntoCalor[] = [];
  evaluaciones: readonly EvaluacionRiesgo[] = [];
  alertas: readonly Alerta[] = [];
  ocupado = false;
  estado = 'Sin datos cargados';
  async cargar(): Promise<void> {
    if (this.ocupado) return;
    this.ocupado = true;
    try {
      await this.demo.ingesta.ejecutar();
      this.puntos = await this.demo.consulta.ejecutar();
      this.evaluaciones = this.demo.evaluaciones();
      this.alertas = this.demo.alertas();
      this.estado = 'Demostración local completada';
    } catch { this.estado = 'No se completó la demostración'; }
    finally { this.ocupado = false; }
  }
}
