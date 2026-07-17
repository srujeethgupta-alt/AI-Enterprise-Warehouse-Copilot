import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { MatSnackBar } from '@angular/material/snack-bar';
import { catchError, throwError } from 'rxjs';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const router = inject(Router);
  const snack = inject(MatSnackBar);
  const token = localStorage.getItem('warehouse_copilot_token');
  return next(token ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : request).pipe(
    catchError((error: HttpErrorResponse) => {
      if (error.status === 401 && token && !request.url.endsWith('/auth/login')) {
        localStorage.removeItem('warehouse_copilot_token');
        localStorage.removeItem('warehouse_copilot_user');
        snack.open('Your session expired. Please sign in again.', 'Dismiss', { duration: 5000 });
        void router.navigateByUrl('/login');
      } else if (error.status === 0) {
        snack.open('The backend is unavailable. Check that it is running on port 8001.', 'Dismiss', { duration: 5000 });
      }
      return throwError(() => error);
    }),
  );
};
