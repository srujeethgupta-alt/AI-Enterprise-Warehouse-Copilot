import { Component, input } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { Citation } from '../../models/chat.models';

@Component({ selector: 'app-citation-card', standalone: true, imports: [MatCardModule], template: '<mat-card class="citation"><strong>{{ citation().document }}</strong><span>Page {{ citation().page }}</span></mat-card>', styles: ['.citation{padding:10px 14px;display:flex;gap:12px;justify-content:space-between;background:#f5f7fb}'] })
export class CitationCardComponent { citation = input.required<Citation>(); }
