import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter, UrlTree } from '@angular/router';

import { AuthService } from './core/auth/auth.service';
import { roleGuard } from './core/guards/role.guard';
import { ChatService } from './core/services/chat.service';
import { LayoutComponent } from './features/layout/layout';
import { DocumentsComponent } from './features/documents/documents';
import { EvaluationComponent } from './features/evaluation/evaluation';
import { ChatComponent } from './features/chat/chat';
import { UserProfile, UserRole } from './shared/models/auth.models';

describe('Phase 6B roles and frontend behavior', () => {
  beforeEach(() => localStorage.clear());

  it('redirects an operator from an inventory-only route to dashboard', () => {
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: AuthService, useValue: { hasAnyRole: () => false } }],
    });
    const result = TestBed.runInInjectionContext(() => roleGuard({ data: { roles: ['admin', 'warehouse_manager', 'inventory_analyst'] } } as never, {} as never));
    expect(result).toBeInstanceOf(UrlTree);
    expect((result as UrlTree).toString()).toBe('/dashboard');
  });

  it.each([
    ['admin', 6], ['warehouse_manager', 5], ['inventory_analyst', 6], ['warehouse_operator', 3],
  ] as [UserRole, number][])('shows the correct sidebar links for %s', (role, expected) => {
    const profile = signal<UserProfile | null>({ id: '1', email: `${role}@example.com`, role });
    TestBed.configureTestingModule({
      imports: [LayoutComponent],
      providers: [provideRouter([]), { provide: AuthService, useValue: { user: profile, role, logout: () => undefined } }],
    });
    const fixture = TestBed.createComponent(LayoutComponent);
    fixture.detectChanges();
    expect(fixture.componentInstance.visibleLinks().length).toBe(expected);
  });

  it('posts a normal chat query through the configured API URL', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const service = TestBed.inject(ChatService);
    const http = TestBed.inject(HttpTestingController);
    service.query({ question: 'Where is SKU-1042?', top_k: 3 }).subscribe(response => expect(response.route_used).toBe('inventory_lookup'));
    const request = http.expectOne('http://127.0.0.1:8001/chat/query');
    expect(request.request.method).toBe('POST');
    expect(request.request.body.question).toBe('Where is SKU-1042?');
    request.flush({ answer: 'Structured inventory answer', route_used: 'inventory_lookup', data: [], citations: [], retrieved_chunks: [], chat_id: '1' });
  });

  it('submits a quick question immediately with one click', () => {
    TestBed.configureTestingModule({ imports: [ChatComponent], providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(ChatComponent);
    const component = fixture.componentInstance;
    component.streaming.set(false);
    component.useQuestion('Where is SKU-1042 located?');
    expect(component.messages()[0]).toEqual({ role: 'user', content: 'Where is SKU-1042 located?' });
    expect(component.loading()).toBe(true);
    const request = TestBed.inject(HttpTestingController).expectOne('http://127.0.0.1:8001/chat/query');
    expect(request.request.body.question).toBe('Where is SKU-1042 located?');
    request.flush({ answer: 'Located in WH-03', route_used: 'inventory_lookup', data: [], citations: [], retrieved_chunks: [], chat_id: '1' });
    expect(component.loading()).toBe(false);
    expect(component.messages()[1].content).toBe('Located in WH-03');
  });

  it('shows document actions only to administrators', () => {
    const fixtureFor = (role: UserRole) => {
      TestBed.resetTestingModule();
      TestBed.configureTestingModule({ imports: [DocumentsComponent], providers: [provideHttpClient(), provideHttpClientTesting(), { provide: AuthService, useValue: { role } }] });
      const fixture = TestBed.createComponent(DocumentsComponent);
      return fixture.componentInstance.isAdmin;
    };
    expect(fixtureFor('admin')).toBe(true);
    expect(fixtureFor('warehouse_operator')).toBe(false);
  });

  it('allows only admin and inventory analyst to run evaluations', () => {
    const canRunFor = (role: UserRole) => {
      TestBed.resetTestingModule();
      TestBed.configureTestingModule({ imports: [EvaluationComponent], providers: [provideHttpClient(), provideHttpClientTesting(), { provide: AuthService, useValue: { role } }] });
      return TestBed.createComponent(EvaluationComponent).componentInstance.canRun();
    };
    expect(canRunFor('admin')).toBe(true);
    expect(canRunFor('inventory_analyst')).toBe(true);
    expect(canRunFor('warehouse_manager')).toBe(false);
    expect(canRunFor('warehouse_operator')).toBe(false);
  });
});
