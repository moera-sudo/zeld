// SPDX-License-Identifier: AGPL-3.0-or-later
// What the auth feature needs from the outside.
import { AuthUser } from '../../../shared/domain/types';
import { LoginCredentials } from '../domain/authRules';

export interface AuthGateway {
  login(credentials: LoginCredentials): Promise<string>;
  // Uses the HttpOnly cookie, like logout
  refresh(): Promise<string>;
  logout(): Promise<void>;
  getMe(accessToken: string): Promise<AuthUser>;
  confirmPassword(password: string): Promise<void>;
}

export interface SessionStore {
  getUser(): AuthUser | null;
  save(user: AuthUser, accessToken: string): void;
  clear(): void;
}
