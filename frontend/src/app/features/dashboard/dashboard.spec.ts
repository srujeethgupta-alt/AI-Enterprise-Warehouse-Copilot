import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { DashboardComponent } from './dashboard';

describe('Dashboard inventory risk', () => {
  it('counts the three classified levels without counting unknowns as healthy', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(DashboardComponent);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    const levels = ['Critical', 'At Risk', 'Healthy', 'Healthy', 'At Risk', 'Healthy', 'Unknown'];
    for (const request of http.match(() => true)) {
      const url = request.request.url;
      if (url.endsWith('/inventory')) request.flush(levels.map(risk_level => ({ risk_level })));
      else if (url.endsWith('/health')) request.flush({ status: 'ok' });
      else request.flush([]);
    }
    fixture.detectChanges();
    const cards = Array.from<HTMLElement>(fixture.nativeElement.querySelectorAll('.cards mat-card'));
    for (const [label, total] of Object.entries({ Critical: 1, 'At Risk': 2, Healthy: 3, 'Inventory records': 7 })) {
      const card = cards.find(c => c.querySelector('span')?.textContent === label);
      expect(card?.querySelector('strong')?.textContent).toBe(String(total));
    }
  });
});
