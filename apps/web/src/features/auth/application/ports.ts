import { AuthUser } from '../../../shared/domain/types';
import { LoginCredentials, LoginResult } from '../domain/authRules';

export interface SystemBootStatus {
  initialized: boolean;
  network: 'testnet' | 'mainnet';
}

export interface AuthGateway {
  getSystemStatus(): Promise<SystemBootStatus>;
  login(creds: LoginCredentials): Promise<LoginResult>;
  logout(): Promise<void>;
  getMe(): Promise<AuthUser>;
}