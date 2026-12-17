// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../shared/domain/types';
import { SettingsGateway } from '../application/ports';
import { AdminSettings } from '../domain/settingsTypes';

const delay = (ms = 350) => new Promise((r) => setTimeout(r, ms));

let mockSettings: AdminSettings = {
  companyName: 'Acme Crypto KZ',
  adminName: 'Alikhan',
  adminLogin: 'admin',
  network: 'testnet',
  lightwalletdUrl: 'https://testnet.zec.rocks:443',
  walletAddress:
    'utest1q8k9m2x4v7n0p3r5t6y8u1w2e3r4t5y6u7i8o9p0a1s2d3f4g5h6j7k8l9z0x1c2v3b4n5m',
  znsName: 'acme-payroll.zec',
  shieldedBalance: 7_000_000_000n, // 70.00 TAZ
  usdPerZec: 300,
  salaryCurrency: 'USD',
  rateSource: 'coingecko',
  timezone: 'Asia/Almaty',
  paydayRule: 'day_25_10_00',
};

const NEW_TEST_WORDS = [
  'brisk', 'cabin', 'cable', 'cactus', 'cage', 'cake',
  'call', 'calm', 'camera', 'camp', 'canal', 'cancel',
  'candy', 'cannon', 'canoe', 'canvas', 'canyon', 'capable',
  'capital', 'captain', 'car', 'carbon', 'card', 'cargo',
];

export const settingsMock = (): SettingsGateway => ({
  getSettings: async () => {
    await delay(200);
    return { ...mockSettings };
  },
  updateCompanyProfile: async ({ companyName, adminName }) => {
    await delay(300);
    mockSettings = { ...mockSettings, companyName, adminName };
  },
  changePassword: async ({ currentPassword, newPassword }) => {
    await delay(400);
    if (currentPassword !== 'AdminPassword123!') {
      throw new DomainError('INVALID_PASSWORD', 'The current password is incorrect');
    }
    if (newPassword.length < 10) {
      throw new DomainError('WEAK_PASSWORD', 'The new password is shorter than 10 characters');
    }
  },
  updateNetwork: async (url) => {
    await delay(300);
    mockSettings = { ...mockSettings, lightwalletdUrl: url };
  },
  checkLightwalletd: async (url) => {
    await delay(450);
    if (url.includes('fail')) {
      return { ok: false, latencyMs: 0, chain: 'test', blockHeight: 0, error: 'Node unavailable' };
    }
    return { ok: true, latencyMs: 138, chain: 'test', blockHeight: 3_185_110 };
  },
  generateCandidateWallet: async () => {
    await delay(350);
    return {
      words: NEW_TEST_WORDS,
      unifiedAddress:
        'utest1new9m2x4v7n0p3r5t6y8u1w2e3r4t5y6u7i8o9p0a1s2d3f4g5h6j7k8l9z0x1c2v3b8888',
    };
  },
  rotateWallet: async (input) => {
    await delay(450);
    if (input.currentPassword !== 'AdminPassword123!') {
      throw new DomainError('INVALID_PASSWORD', 'Incorrect current administrator password');
    }
    const nextAddr =
      input.mode === 'create'
        ? 'utest1new9m2x4v7n0p3r5t6y8u1w2e3r4t5y6u7i8o9p0a1s2d3f4g5h6j7k8l9z0x1c2v3b8888'
        : 'utest1imp4m2x4v7n0p3r5t6y8u1w2e3r4t5y6u7i8o9p0a1s2d3f4g5h6j7k8l9z0x1c2v3b9999';
    mockSettings = { ...mockSettings, walletAddress: nextAddr, shieldedBalance: 0n };
    return { walletAddress: nextAddr };
  },
  updateCurrencySchedule: async (input) => {
    await delay(300);
    mockSettings = { ...mockSettings, ...input };
  },
  downloadBackup: async (password) => {
    await delay(300);
    if (password !== 'AdminPassword123!') {
      throw new DomainError('INVALID_PASSWORD', 'Incorrect password — key not decrypted');
    }
    return new Blob(
      [
        JSON.stringify(
          {
            format: 'zeldbackup-v1',
            company: mockSettings.companyName,
            network: mockSettings.network,
            exportedAt: new Date().toISOString(),
            ciphertext: 'MOCK_XCHACHA20_ENCRYPTED_KEY',
          },
          null,
          2,
        ),
      ],
      { type: 'application/json' },
    );
  },
  restoreFromBackup: async (file, password) => {
    await delay(500);
    if (!file.name.endsWith('.zeldbackup') && !file.name.endsWith('.json')) {
      throw new DomainError('INVALID_FILE', 'Expected a .zeldbackup file');
    }
    if (password !== 'AdminPassword123!') {
      throw new DomainError('INVALID_PASSWORD', 'Incorrect backup password');
    }
  },
});