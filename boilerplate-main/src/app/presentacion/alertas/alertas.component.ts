import { Component, Input } from '@angular/core';
import { Alerta } from '../../dominio/modelos/alerta.modelo';
@Component({ selector: 'app-alertas', standalone: true, template: `
<section><h2>M5 · Alertas</h2><p>Solo demostración; no se emiten alertas reales.</p>
@for (alerta of alertas; track alerta.id) { <p>{{alerta.mensaje}}</p> } @empty { <p>No hay alertas de ensayo.</p> }
</section>` })
export class AlertasComponent { @Input() alertas: readonly Alerta[] = []; }
