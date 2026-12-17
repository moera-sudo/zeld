// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../../shared/domain/types';
import { LoginCredentials, LoginResult } from '../../domain/authRules';
import { AuthGateway } from '../ports';

export const makeLogin =
  (gateway: AuthGateway) =>
  async (creds: LoginCredentials): Promise<LoginResult> => {
    const cleanLogin = creds.login.trim();
    if (!cleanLogin || !creds.password) {
      throw new DomainError('VALIDATION_ERROR', 'Enter your login and password');
    }
    return gateway.login({ login: cleanLogin, password: creds.password });
  };