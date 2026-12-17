// SPDX-License-Identifier: AGPL-3.0-or-later
import { CurrencyCode, NetworkType, RateSource } from '../../../shared/domain/types';

export type WalletMode = 'create' | 'import';

export interface LightwalletdCheckResult {
  ok: boolean;
  latencyMs: number;
  chain: 'test' | 'main';
  blockHeight: number;
  error?: string;
}

export interface GeneratedWalletPreview {
  words: string[]; // 24 words (shown only on creation, never saved to localStorage)
  unifiedAddress: string;
  znsName?: string;
}

export interface SetupDraft {
  // Step 1
  companyName: string;
  adminName: string;
  adminLogin: string;
  password: string;
  // Step 2
  network: NetworkType;
  lightwalletdUrl: string;
  lightwalletdVerified: boolean;
  // Step 3
  walletMode: WalletMode;
  generatedWords: string[];
  importSecret: string; // seed or spending key on import
  walletAddress: string;
  walletVerifiedWords: boolean;
  // Step 4
  salaryCurrency: CurrencyCode;
  rateSource: RateSource;
  timezone: string;
  paydayRule: 'day_25_10_00' | 'last_business_day';
  // Step 5
  backupDownloaded: boolean;
}

export interface CompleteSetupResult {
  companyName: string;
  walletAddress: string;
  znsName?: string;
}