// SPDX-License-Identifier: AGPL-3.0-or-later
import { CurrencyCode, NetworkType, RateSource } from '../../../shared/domain/types';
import { Zatoshi } from '../../../shared/domain/money';

export type SettingsTab = 'company' | 'network' | 'wallet' | 'currency' | 'backup';

export interface AdminSettings {
  companyName: string;
  adminName: string;
  adminLogin: string;
  network: NetworkType;
  lightwalletdUrl: string;
  walletAddress: string;
  znsName?: string;
  shieldedBalance: Zatoshi;
  usdPerZec: number;
  salaryCurrency: CurrencyCode;
  rateSource: RateSource;
  timezone: string;
  paydayRule: 'day_25_10_00' | 'last_business_day';
}

export interface NodeHealthCheck {
  ok: boolean;
  latencyMs: number;
  chain: 'test' | 'main';
  blockHeight: number;
  error?: string;
}

export interface RotateWalletInput {
  currentPassword: string;
  mode: 'create' | 'import';
  words?: string[];
  importSecret?: string;
}