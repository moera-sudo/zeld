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
  words: string[]; // 24 слова (показываются только при создании, не сохраняются в localStorage)
  unifiedAddress: string;
  znsName?: string;
}

export interface SetupDraft {
  // Шаг 1
  companyName: string;
  adminName: string;
  adminLogin: string;
  password: string;
  // Шаг 2
  network: NetworkType;
  lightwalletdUrl: string;
  lightwalletdVerified: boolean;
  // Шаг 3
  walletMode: WalletMode;
  generatedWords: string[];
  importSecret: string; // seed или spending key при импорте
  walletAddress: string;
  walletVerifiedWords: boolean;
  // Шаг 4
  salaryCurrency: CurrencyCode;
  rateSource: RateSource;
  timezone: string;
  paydayRule: 'day_25_10_00' | 'last_business_day';
  // Шаг 5
  backupDownloaded: boolean;
}

export interface CompleteSetupResult {
  companyName: string;
  walletAddress: string;
  znsName?: string;
}