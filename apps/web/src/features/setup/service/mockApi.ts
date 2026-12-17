// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../shared/domain/types';
import { setMockSystemInitialized } from '../../auth/service/mockApi';
import { SetupGateway } from '../application/ports';
import {
  CompleteSetupResult,
  GeneratedWalletPreview,
  LightwalletdCheckResult,
  SetupDraft,
} from '../domain/setupTypes';

const TEST_WORDS = [
  'abandon', 'ability', 'able', 'about', 'above', 'absent',
  'absorb', 'abstract', 'absurd', 'abuse', 'access', 'accident',
  'account', 'accuse', 'achieve', 'acid', 'acoustic', 'acquire',
  'across', 'act', 'action', 'actor', 'actress', 'actual',
];

const delay = (ms = 400) => new Promise((r) => setTimeout(r, ms));

export const setupMock = (): SetupGateway => ({
  checkLightwalletd: async (url: string): Promise<LightwalletdCheckResult> => {
    await delay(500);
    if (url.includes('fail') || url.includes('bad')) {
      return {
        ok: false,
        latencyMs: 0,
        chain: 'test',
        blockHeight: 0,
        error: 'Connection to the lightwalletd gRPC server timed out',
      };
    }
    return {
      ok: true,
      latencyMs: 142,
      chain: 'test',
      blockHeight: 3_184_920,
    };
  },

  generateWallet: async (): Promise<GeneratedWalletPreview> => {
    await delay(450);
    return {
      words: TEST_WORDS,
      unifiedAddress:
        'utest1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq8x9z2k',
      znsName: 'acme-payroll.zec',
    };
  },

  completeSetup: async (draft: SetupDraft): Promise<CompleteSetupResult> => {
    await delay(600);
    if (!draft.adminLogin) throw new DomainError('INVALID_DATA', 'Login is missing');
    setMockSystemInitialized(true);
    return {
      companyName: draft.companyName,
      walletAddress:
        draft.walletAddress ||
        'utest1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq8x9z2k',
      znsName: `${draft.companyName.toLowerCase().replace(/\s+/g, '-')}.zec`,
    };
  },

  downloadBackup: async (password: string): Promise<Blob> => {
    await delay(300);
    if (!password) throw new DomainError('PASSWORD_REQUIRED', 'A backup password is required');
    const mockPayload = {
      format: 'zeldbackup-v1',
      network: 'testnet',
      cipher: 'Argon2id + XChaCha20-Poly1305',
      createdAt: new Date().toISOString(),
      ciphertext: 'MOCK_ENCRYPTED_SPENDING_KEY_BLOB',
    };
    return new Blob([JSON.stringify(mockPayload, null, 2)], {
      type: 'application/json',
    });
  },
});