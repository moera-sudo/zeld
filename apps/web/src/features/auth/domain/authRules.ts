// SPDX-License-Identifier: AGPL-3.0-or-later
import { Role } from '../../../shared/domain/types';

export function getHomePathByRole(role: Role): string {
  switch (role) {
    case 'admin':
      return '/admin/settings';
    case 'accountant':
      return '/app';
    case 'employee':
      return '/me';
  }
}

export interface LoginCredentials {
  login: string;
  password: string;
}

export interface LoginResult {
  accessToken: string;
  user: {
    id: string;
    login: string;
    name: string;
    role: Role;
    companyName: string;
  };
}