export type UserRole = 'admin' | 'warehouse_manager' | 'inventory_analyst' | 'warehouse_operator';

export interface AuthToken { access_token: string; token_type: string; }
export interface UserProfile { id: string; email: string; full_name?: string; role: UserRole; }
export interface LoginRequest { email: string; password: string; }
