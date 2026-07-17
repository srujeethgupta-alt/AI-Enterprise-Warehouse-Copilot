import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { roleGuard } from './core/guards/role.guard';

export const routes: Routes = [
  { path: 'login', loadComponent: () => import('./features/auth/login/login').then(m => m.LoginComponent) },
  {
    path: '', canActivate: [authGuard], loadComponent: () => import('./features/layout/layout').then(m => m.LayoutComponent),
    children: [
      { path: 'dashboard', loadComponent: () => import('./features/dashboard/dashboard').then(m => m.DashboardComponent) },
      { path: 'chat', loadComponent: () => import('./features/chat/chat').then(m => m.ChatComponent) },
      { path: 'documents', loadComponent: () => import('./features/documents/documents').then(m => m.DocumentsComponent) },
      { path: 'inventory', canActivate: [roleGuard], data: { roles: ['admin', 'warehouse_manager', 'inventory_analyst'] }, loadComponent: () => import('./features/inventory/inventory').then(m => m.InventoryComponent) },
      { path: 'replenishment', canActivate: [roleGuard], data: { roles: ['admin', 'warehouse_manager', 'inventory_analyst'] }, loadComponent: () => import('./features/replenishment/replenishment').then(m => m.ReplenishmentComponent) },
      { path: 'evaluation', canActivate: [roleGuard], data: { roles: ['admin', 'inventory_analyst'] }, loadComponent: () => import('./features/evaluation/evaluation').then(m => m.EvaluationComponent) },
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
    ],
  },
  { path: '**', redirectTo: 'dashboard' },
];
