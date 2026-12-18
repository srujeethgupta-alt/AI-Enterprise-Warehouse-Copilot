import { computed, inject, Injectable, signal } from '@angular/core';
import { tap, switchMap } from 'rxjs';
import { ApiService } from '../services/api.service';
import { AuthToken, LoginRequest, UserProfile, UserRole } from '../../shared/models/auth.models';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private api = inject(ApiService);
  private readonly tokenKey = 'warehouse_copilot_token';
  private readonly userKey = 'warehouse_copilot_user';
  private userSignal = signal<UserProfile | null>(this.readUser());
  readonly user = this.userSignal.asReadonly();
  readonly isAuthenticated = computed(() => !!this.userSignal() && !!this.token);

  get token() { return localStorage.getItem(this.tokenKey); }
  get role(): UserRole | null { return this.userSignal()?.role ?? null; }

  login(credentials: LoginRequest) {
    return this.api.post<AuthToken>('/auth/login', credentials).pipe(
      tap(result => localStorage.setItem(this.tokenKey, result.access_token)),
      switchMap(() => this.api.get<UserProfile>('/auth/me')),
      tap(user => {
        localStorage.setItem(this.userKey, JSON.stringify(user));
        this.userSignal.set(user);
      }),
    );
  }

  logout() {
    localStorage.removeItem(this.tokenKey);
    localStorage.removeItem(this.userKey);
    this.userSignal.set(null);
  }

  hasAnyRole(roles: UserRole[]) { return !!this.role && roles.includes(this.role); }

  private readUser(): UserProfile | null {
    try { return JSON.parse(localStorage.getItem(this.userKey) || 'null'); }
    catch { return null; }
  }
}
