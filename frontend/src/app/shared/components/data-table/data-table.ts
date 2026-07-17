import { Component, input } from '@angular/core';
import { JsonPipe } from '@angular/common';

@Component({ selector: 'app-data-table', standalone: true, imports: [JsonPipe], template: '<pre>{{ rows() | json }}</pre>', styles: ['pre{overflow:auto;background:#f7f8fa;padding:12px;border-radius:8px}'] })
export class DataTableComponent { rows = input<unknown[]>([]); }
