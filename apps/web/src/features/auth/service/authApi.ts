// SPDX-License-Identifier: AGPL-3.0-or-later
// Authentication endpoints of the Zeld API.
import { Role } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { AuthGateway } from '../application/ports';

export interface TokenDto {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
}

interface MeDto {
  id: string;
  login: string;
  role: Role;
  company: { id: string; name: string };
}

export const authApi = (http: HttpClient): AuthGateway => ({
  login: async (credentials) => {
    const tokens = await http.post<TokenDto>('/auth/login', credentials, { token: null });
    return tokens.access_token;
  },

  refresh: async () => {
    const tokens = await http.post<TokenDto>('/auth/refresh', undefined, { token: null });
    return tokens.access_token;
  },

  logout: () => http.post<void>('/auth/logout', undefined, { token: null }),

  getMe: async (accessToken) => {
    const me = await http.get<MeDto>('/auth/me', { token: accessToken });
    return { id: me.id, login: me.login, role: me.role, companyName: me.company.name };
  },

  confirmPassword: async (password) => {
    await http.post('/auth/password/confirm', { password });
  },
});
