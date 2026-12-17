// SPDX-License-Identifier: AGPL-3.0-or-later
import { CurrencyCode, RateSource } from '../../../shared/domain/types';
import { AdminSettings, NodeHealthCheck, RotateWalletInput } from '../domain/settingsTypes';

export interface SettingsGateway {
  getSettings(): Promise<AdminSettings>;
  updateCompanyProfile(input: { companyName: string; adminName: string }): Promise<void>;
  changePassword(input: { currentPassword: string; newPassword: string }): Promise<void>;
  updateNetwork(url: string): Promise<void>;
  checkLightwalletd(url: string): Promise<NodeHealthCheck>;
  generateCandidateWallet(): Promise<{ words: string[]; unifiedAddress: string }>;
  rotateWallet(input: RotateWalletInput): Promise<{ walletAddress: string }>;
  updateCurrencySchedule(input: {
    salaryCurrency: CurrencyCode;
    rateSource: RateSource;
    timezone: string;
    paydayRule: 'day_25_10_00' | 'last_business_day';
  }): Promise<void>;
  downloadBackup(password: string): Promise<Blob>;
  restoreFromBackup(file: File, password: string): Promise<void>;
}