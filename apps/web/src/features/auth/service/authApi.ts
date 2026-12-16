import { AuthUser } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { AuthGateway, SystemBootStatus } from '../application/ports';
import { LoginCredentials, LoginResult } from '../domain/authRules';

export const authApi = (http: HttpClient): AuthGateway => ({
  // TODO: сверить точный путь с FastAPI
  getSystemStatus: () => http.get<SystemBootStatus>('/system/status'),

  login: (creds: LoginCredentials) =>
    http.post<LoginResult>('/auth/login', {
      login: creds.login,
      password: creds.password,
    }),

  logout: () => http.post<void>('/auth/logout'),

  getMe: () => http.get<AuthUser>('/auth/me'),
});