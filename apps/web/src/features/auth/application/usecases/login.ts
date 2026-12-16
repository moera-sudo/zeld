import { DomainError } from '../../../../shared/domain/types';
import { LoginCredentials, LoginResult } from '../../domain/authRules';
import { AuthGateway } from '../ports';

export const makeLogin =
  (gateway: AuthGateway) =>
  async (creds: LoginCredentials): Promise<LoginResult> => {
    const cleanLogin = creds.login.trim();
    if (!cleanLogin || !creds.password) {
      throw new DomainError('VALIDATION_ERROR', 'Введите логин и пароль');
    }
    return gateway.login({ login: cleanLogin, password: creds.password });
  };