import { Component, DOCUMENT, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

@Component({
  selector: 'app-theme-toggle',
  imports: [MatButtonModule, MatIconModule],
  template: `
    <button mat-icon-button type="button" aria-label="Dark mode" [attr.aria-pressed]="dark()"
            [title]="dark() ? 'Switch to light mode' : 'Switch to dark mode'" (click)="toggle()">
      <mat-icon>{{ dark() ? 'light_mode' : 'dark_mode' }}</mat-icon>
    </button>
  `,
})
export class ThemeToggleComponent {
  private readonly root = inject(DOCUMENT).documentElement;
  private readonly key = 'warehouse_copilot_theme';
  readonly dark = signal(localStorage.getItem(this.key) === 'dark');

  constructor() {
    this.root.classList.toggle('dark-mode', this.dark());
  }

  toggle() {
    this.dark.set(this.root.classList.toggle('dark-mode'));
    localStorage.setItem(this.key, this.dark() ? 'dark' : 'light');
  }
}
