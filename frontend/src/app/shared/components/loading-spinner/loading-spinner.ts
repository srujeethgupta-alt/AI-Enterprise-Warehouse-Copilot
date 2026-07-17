import { Component } from '@angular/core';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';

@Component({ selector: 'app-loading-spinner', standalone: true, imports: [MatProgressSpinnerModule], template: '<div class="loading"><mat-spinner diameter="38" /></div>', styles: ['.loading{display:grid;place-items:center;padding:32px}'] })
export class LoadingSpinnerComponent {}
