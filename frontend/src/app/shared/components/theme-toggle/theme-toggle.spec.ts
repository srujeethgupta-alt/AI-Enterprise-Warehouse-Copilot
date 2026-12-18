import { TestBed } from '@angular/core/testing';
import { ThemeToggleComponent } from './theme-toggle';

describe('Dark mode', () => {
  afterEach(() => {
    localStorage.removeItem('warehouse_copilot_theme');
    document.documentElement.classList.remove('dark-mode');
  });

  it('restores the selected theme and lets the user return to light mode', () => {
    const first = TestBed.createComponent(ThemeToggleComponent);
    first.detectChanges();
    const root = document.documentElement;
    expect(root.classList.contains('dark-mode')).toBe(false);
    first.nativeElement.querySelector('button').click();
    expect(root.classList.contains('dark-mode')).toBe(true);
    first.destroy();
    root.classList.remove('dark-mode');
    const next = TestBed.createComponent(ThemeToggleComponent);
    next.detectChanges();
    expect(root.classList.contains('dark-mode')).toBe(true);
    const toggle = next.nativeElement.querySelector('button');
    expect(toggle.getAttribute('aria-pressed')).toBe('true');
    toggle.click();
    expect(root.classList.contains('dark-mode')).toBe(false);
    expect(localStorage.getItem('warehouse_copilot_theme')).toBe('light');
  });
});
