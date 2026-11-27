import { Component, Input } from '@angular/core';
import { PuntoCalor } from '../../dominio/modelos/punto-calor.modelo';
import { EvaluacionRiesgo } from '../../dominio/modelos/evaluacion-riesgo.modelo';
@Component({ selector: 'app-monitoreo', standalone: true, template: `
<section><h2>M2 / M4 · Puntos de calor y monitoreo</h2>
<p>Registros ficticios para verificar la separación de capas. El mapa WebGIS queda pendiente.</p>
<table><thead><tr><th>ID</th><th>Latitud</th><th>Longitud</th><th>Fecha UTC</th></tr></thead><tbody>
@for (punto of puntos; track punto.id) { <tr><td>{{punto.id}}</td><td>{{punto.latitud}}</td><td>{{punto.longitud}}</td><td>{{punto.fechaUtc}}</td></tr> }
@empty { <tr><td colspan="4">Sin datos de demostración cargados.</td></tr> }
</tbody></table></section>
<section><h2>M3 · Evaluación experimental</h2><p>No existen reglas validadas de riesgo.</p>
@for (item of evaluaciones; track item.puntoId) { <p>{{item.puntoId}}: {{item.nivel}}</p> }</section>` })
export class MonitoreoComponent {
  @Input() puntos: readonly PuntoCalor[] = [];
  @Input() evaluaciones: readonly EvaluacionRiesgo[] = [];
}
