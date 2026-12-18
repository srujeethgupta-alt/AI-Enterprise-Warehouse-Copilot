import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { ThemeToggleComponent } from '../../../shared/components/theme-toggle/theme-toggle';
import { AuthService } from '../../../core/auth/auth.service';

@Component({
  selector: 'app-login', standalone: true,
  imports: [ThemeToggleComponent, ReactiveFormsModule, MatCardModule, MatFormFieldModule, MatInputModule, MatButtonModule, MatIconModule, MatSnackBarModule],
  template: `
    <main class="login-shell">
      <section class="brand-panel"><div class="logo"><mat-icon>warehouse</mat-icon></div><h1>Enterprise Warehouse<br>AI Copilot</h1><p>Grounded operational intelligence for modern warehouse teams.</p></section>
      <mat-card class="login-card"><app-theme-toggle/><mat-card-header><mat-card-title>Welcome back</mat-card-title><mat-card-subtitle>Sign in with your warehouse account</mat-card-subtitle></mat-card-header>
        <mat-card-content><form [formGroup]="form" (ngSubmit)="submit()">
          <mat-form-field appearance="outline"><mat-label>Email</mat-label><input matInput type="email" formControlName="email" autocomplete="username"><mat-icon matSuffix>mail</mat-icon></mat-form-field>
          <mat-form-field appearance="outline"><mat-label>Password</mat-label><input matInput type="password" formControlName="password" autocomplete="current-password"><mat-icon matSuffix>lock</mat-icon></mat-form-field>
          <button mat-flat-button type="submit" [disabled]="form.invalid || loading()">{{ loading() ? 'Signing in…' : 'Sign in' }}</button>
        </form><div class="demo"><strong>Demo admin</strong><span>admin@example.com / Admin&#64;123</span></div></mat-card-content>
      </mat-card>
    </main>`,
  styles: [`
    app-theme-toggle{position:absolute;right:12px;top:12px}.login-card mat-card-header{padding-right:36px}
    .login-shell{min-height:100vh;display:grid;grid-template-columns:1.1fr .9fr;background:linear-gradient(135deg,#102a43,#176b87);align-items:center;padding:7vw;gap:8vw}.brand-panel{color:white}.logo{width:64px;height:64px;border-radius:16px;background:#38bdf8;display:grid;place-items:center}.logo mat-icon{font-size:34px;width:34px;height:34px}.brand-panel h1{font-size:44px;line-height:1.1;margin:24px 0 16px}.brand-panel p{font-size:18px;max-width:500px;color:#d8edf5}.login-card{padding:24px;max-width:440px;width:100%}form{display:grid;gap:8px;margin-top:24px}form button{height:48px}.demo{margin-top:20px;padding:12px;border-radius:8px;background:#f3f6f9;display:grid;font-size:13px}@media(max-width:800px){.login-shell{grid-template-columns:1fr;padding:24px}.brand-panel{display:none}}
  `]
})
export class LoginComponent {
  private fb=inject(FormBuilder); private auth=inject(AuthService); private router=inject(Router); private snack=inject(MatSnackBar);
  loading=signal(false); form=this.fb.nonNullable.group({email:['admin@example.com',[Validators.required,Validators.email]],password:['Admin@123',Validators.required]});
  submit(){if(this.form.invalid)return;this.loading.set(true);this.auth.login(this.form.getRawValue()).subscribe({next:()=>this.router.navigateByUrl('/dashboard'),error:err=>{this.loading.set(false);this.snack.open(err.error?.detail||'Login failed','Dismiss',{duration:4000})}})}
}
