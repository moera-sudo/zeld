// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { env } from '../../../shared/config/env';
import { useAuthStore } from '../../auth';
import { SettingsGateway } from '../application/ports';
import { AdminSettings, NodeHealthCheck } from '../domain/settingsTypes';

interface AdminSettingsDto {
  company_name: string;
  admin_name: string;
  admin_login: string;
  network: 'testnet' | 'mainnet';
  lightwalletd_url: string;
  wallet_address: string;
  zns_name?: string;
  shielded_balance_zatoshi: string;
  usd_per_zec: number;
  salary_currency: 'USD' | 'KZT' | 'ZEC';
  rate_source: 'coingecko' | 'manual';
  timezone: string;
  payday_rule: 'day_25_10_00' | 'last_business_day';
}

export const settingsApi = (http: HttpClient): SettingsGateway => ({
  getSettings: async (): Promise<AdminSettings> => {
    const d = await http.get<AdminSettingsDto>('/admin/settings');
    return {
      companyName: d.company_name,
      adminName: d.admin_name,
      adminLogin: d.admin_login,
      network: d.network,
      lightwalletdUrl: d.lightwalletd_url,
      walletAddress: d.wallet_address,
      znsName: d.zns_name,
      shieldedBalance: BigInt(d.shielded_balance_zatoshi),
      usdPerZec: d.usd_per_zec,
      salaryCurrency: d.salary_currency,
      rateSource: d.rate_source,
      timezone: d.timezone,
      paydayRule: d.payday_rule,
    };
  },
  updateCompanyProfile: (input) =>
    http.post('/admin/settings/company', {
      company_name: input.companyName,
      admin_name: input.adminName,
    }),
  changePassword: (input) =>
    http.post('/admin/settings/password', {
      current_password: input.currentPassword,
      new_password: input.newPassword,
    }),
  updateNetwork: (url) => http.post('/admin/settings/network', { lightwalletd_url: url }),
  checkLightwalletd: (url) => http.post<NodeHealthCheck>('/setup/check-lightwalletd', { url }),
  generateCandidateWallet: () => http.post('/admin/settings/wallet/generate'),
  rotateWallet: (input) =>
    http.post('/admin/settings/wallet/rotate', {
      current_password: input.currentPassword,
      mode: input.mode,
      seed_words: input.words,
      import_secret: input.importSecret,
    }),
  updateCurrencySchedule: (input) =>
    http.post('/admin/settings/schedule', {
      salary_currency: input.salaryCurrency,
      rate_source: input.rateSource,
      timezone: input.timezone,
      payday_rule: input.paydayRule,
    }),
  downloadBackup: (password) => http.postBlob('/admin/settings/backup', { password }),
  restoreFromBackup: async (file, password) => {
    const fd = new FormData();
    fd.append('backup_file', file);
    fd.append('password', password);
    const token = useAuthStore.getState().accessToken;
    const res = await fetch(`${env.apiUrl}/admin/settings/restore`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
      body: fd,
    });
    if (!res.ok) throw new DomainError('RESTORE_FAILED', 'Failed to restore from backup');
  },
});