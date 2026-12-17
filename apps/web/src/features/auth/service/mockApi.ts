// SPDX-License-Identifier: AGPL-3.0-or-later
import { AuthUser, DomainError } from '../../../shared/domain/types';
import { AuthGateway, SystemBootStatus } from '../application/ports';
import { LoginCredentials, LoginResult } from '../domain/authRules';

// Temporary mock state (synced with setupMock via sessionStorage, demo only)
const INIT_KEY = 'zeld_mock_initialized';

export const setMockSystemInitialized = (val: boolean) => {
  sessionStorage.setItem(INIT_KEY, val ? '1' : '0');
};

let failedAttempts = 0;
let lockedUntil = 0;
let currentMockUser: AuthUser | null = null;

const MOCK_USERS: Record<string, { password: string; user: AuthUser }> = {
  admin: {
    password: 'AdminPassword123!',
    user: {
      id: 'u-admin',
      login: 'admin',
      name: 'Alikhan (Admin)',
      role: 'admin',
      companyName: 'Acme Crypto KZ',
    },
  },
  accountant: {
    password: 'Accountant123!',
    user: {
      id: 'u-acc',
      login: 'accountant',
      name: 'Aigul (Accountant)',
      role: 'accountant',
      companyName: 'Acme Crypto KZ',
    },
  },
  employee: {
    password: 'Employee123!',
    user: {
      id: 'u-emp',
      login: 'employee',
      name: 'Timur (Employee)',
      role: 'employee',
      companyName: 'Acme Crypto KZ',
    },
  },
};

const delay = (ms = 350) => new Promise((r) => setTimeout(r, ms));

export const authMock = (): AuthGateway => ({
  getSystemStatus: async (): Promise<SystemBootStatus> => {
    await delay(150);
    return {
      initialized: sessionStorage.getItem(INIT_KEY) === '1',
      network: 'testnet',
    };
  },

  login: async (creds: LoginCredentials): Promise<LoginResult> => {
    await delay(400);

    if (Date.now() < lockedUntil) {
      const sec = Math.ceil((lockedUntil - Date.now()) / 1000);
      throw new DomainError(
        'ACCOUNT_LOCKED',
        `Too many failed attempts. Try again in ${sec} s.`,
      );
    }

    const record = MOCK_USERS[creds.login];
    if (!record || record.password !== creds.password) {
      failedAttempts += 1;
      if (failedAttempts >= 4) {
        lockedUntil = Date.now() + 30_000;
        failedAttempts = 0;
        throw new DomainError(
          'ACCOUNT_LOCKED',
          'Sign-in is locked for 30 seconds after several failed attempts.',
        );
      }
      throw new DomainError(
        'INVALID_CREDENTIALS',
        `Incorrect login or password (attempts left: ${4 - failedAttempts})`,
      );
    }

    failedAttempts = 0;
    currentMockUser = record.user;
    return {
      accessToken: `mock-jwt-${record.user.role}`,
      user: record.user,
    };
  },

  logout: async () => {
    await delay(100);
    currentMockUser = null;
  },

  getMe: async () => {
    if (!currentMockUser) throw new DomainError('UNAUTHORIZED', 'Sign-in required');
    return currentMockUser;
  },
});