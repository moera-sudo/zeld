// SPDX-License-Identifier: AGPL-3.0-or-later
import { HttpClient } from '../../../shared/http/httpClient';
import { SetupGateway } from '../application/ports';
import {
  CompleteSetupResult,
  GeneratedWalletPreview,
  LightwalletdCheckResult,
  SetupDraft,
} from '../domain/setupTypes';

export const setupApi = (http: HttpClient): SetupGateway => ({
  // TODO: confirm endpoints with the backend
  checkLightwalletd: (url: string) =>
    http.post<LightwalletdCheckResult>('/setup/check-lightwalletd', { url }),

  generateWallet: () =>
    http.post<GeneratedWalletPreview>('/setup/wallet/generate'),

  completeSetup: (draft: SetupDraft) =>
    http.post<CompleteSetupResult>('/setup/complete', {
      company_name: draft.companyName,
      admin_name: draft.adminName,
      admin_login: draft.adminLogin,
      password: draft.password,
      network: draft.network,
      lightwalletd_url: draft.lightwalletdUrl,
      wallet_mode: draft.walletMode,
      seed_words: draft.walletMode === 'create' ? draft.generatedWords : undefined,
      import_secret: draft.walletMode === 'import' ? draft.importSecret : undefined,
      salary_currency: draft.salaryCurrency,
      rate_source: draft.rateSource,
      timezone: draft.timezone,
      payday_rule: draft.paydayRule,
    }),

  downloadBackup: (password: string) =>
    http.postBlob('/setup/backup', { password }),
});