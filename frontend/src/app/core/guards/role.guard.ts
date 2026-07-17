import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../auth/auth.service';
import { UserRole } from '../../shared/models/auth.models';

export const roleGuard: CanActivateFn = route => {
  const auth = inject(AuthService);
  const roles = (route.data?.['roles'] || []) as UserRole[];
  return !roles.length || auth.hasAnyRole(roles) ? true : inject(Router).createUrlTree(['/dashboard']);
};
