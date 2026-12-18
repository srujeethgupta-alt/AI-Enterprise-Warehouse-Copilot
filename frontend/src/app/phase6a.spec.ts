import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter, Router, UrlTree } from '@angular/router';
import { vi } from 'vitest';

import { AuthService } from './core/auth/auth.service';
import { authGuard } from './core/guards/auth.guard';
import { ChatService } from './core/services/chat.service';
import { LayoutComponent } from './features/layout/layout';
import { UserProfile } from './shared/models/auth.models';

describe('Phase 6A frontend foundation', () => {
  beforeEach(() => localStorage.clear());

  it('stores JWT and profile after login, then clears both on logout', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const auth = TestBed.inject(AuthService);
    const http = TestBed.inject(HttpTestingController);
    // Opening a protected page runs the guard before the first login.
    expect(auth.isAuthenticated()).toBe(false);
    let completed = false;
    auth.login({ email: 'admin@example.com', password: 'Admin@123' }).subscribe(() => completed = true);
    http.expectOne('http://127.0.0.1:8001/auth/login').flush({ access_token: 'test-jwt', token_type: 'bearer' });
    http.expectOne('http://127.0.0.1:8001/auth/me').flush({ id: '1', email: 'admin@example.com', role: 'admin' });
    expect(completed).toBe(true);
    expect(localStorage.getItem('warehouse_copilot_token')).toBe('test-jwt');
    expect(auth.role).toBe('admin');
    auth.logout();
    expect(localStorage.getItem('warehouse_copilot_token')).toBeNull();
    expect(localStorage.getItem('warehouse_copilot_user')).toBeNull();
  });

  it('redirects an unauthenticated route to login', () => {
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: AuthService, useValue: { isAuthenticated: () => false } }],
    });
    const result = TestBed.runInInjectionContext(() => authGuard({} as never, {} as never));
    expect(result).toBeInstanceOf(UrlTree);
    expect((result as UrlTree).toString()).toBe('/login');
  });

  it('shows all six sidebar links to an admin', async () => {
    const profile = signal<UserProfile | null>({ id: '1', email: 'admin@example.com', role: 'admin' });
    const logout = vi.fn();
    TestBed.configureTestingModule({
      imports: [LayoutComponent],
      providers: [provideRouter([]), { provide: AuthService, useValue: { user: profile, role: 'admin', logout } }],
    });
    const fixture = TestBed.createComponent(LayoutComponent);
    fixture.detectChanges();
    expect(fixture.componentInstance.visibleLinks().length).toBe(6);
    expect(fixture.nativeElement.textContent).toContain('Copilot Chat');
    expect(fixture.nativeElement.textContent).toContain('Evaluation');
    const router = TestBed.inject(Router);
    const navigate = vi.spyOn(router, 'navigateByUrl');
    fixture.componentInstance.logout();
    expect(logout).toHaveBeenCalledOnce();
    expect(navigate).toHaveBeenCalledWith('/login');
  });

  it('parses POST SSE chunks and sends the JWT authorization header', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient()] });
    localStorage.setItem('warehouse_copilot_token', 'stream-jwt');
    const encoder = new TextEncoder();
    const body = new ReadableStream({
      start(controller) {
        controller.enqueue(encoder.encode('event: route\ndata: {"route_used":"low_stock"}\n\n'));
        controller.enqueue(encoder.encode('event: done\ndata: {"status":"completed","chat_id":"1"}\n\n'));
        controller.close();
      },
    });
    const fetchMock = vi.fn().mockResolvedValue(new Response(body, { status: 200, headers: { 'Content-Type': 'text/event-stream' } }));
    vi.stubGlobal('fetch', fetchMock);
    const events: string[] = [];
    await new Promise<void>((resolve, reject) => {
      TestBed.inject(ChatService).streamChat(
        { question: 'Show low-stock items' },
        event => events.push(event.event),
        reject,
        resolve,
      );
    });
    expect(events).toEqual(['route', 'done']);
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>)['Authorization']).toBe('Bearer stream-jwt');
    expect(init.method).toBe('POST');
    vi.unstubAllGlobals();
  });
});
