// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup wizard endpoints of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import { TokenDto } from '../../auth';
import { CompanySettingsDto, toCompanySettings } from '../../settings';
import { SetupGateway } from '../application/ports';
import { SetupStatus } from '../domain/setupTypes';

interface CreatedWalletDto {
  seed_phrase: string[];
  birthday_height: number;
}

export const setupApi = (http: HttpClient): SetupGateway => ({
  getStatus: () => http.get<SetupStatus>('/setup/status', { token: null }),

  createCompany: async (company) => {
    const body = {
      setup_code: company.setupCode,
      company_name: company.companyName,
      currency: company.currency,
      timezone: company.timezone,
      login: company.login,
      password: company.password,
    };
    const tokens = await http.post<TokenDto>('/setup/company', body, { token: null });
    return tokens.access_token;
  },

  createWallet: async (password) => {
    const created = await http.post<CreatedWalletDto>('/setup/wallet', { password });
    return { seedPhrase: created.seed_phrase, birthdayHeight: created.birthday_height };
  },

  confirmSeed: (words) => http.post<void>('/setup/wallet/confirm', { words }),

  importWallet: (wallet) =>
    http.post<void>('/setup/wallet/import', {
      seed_phrase: wallet.seedPhrase,
      password: wallet.password,
      birthday_height: wallet.birthdayHeight,
    }),

  complete: async (settings) => {
    const dto = await http.post<CompanySettingsDto>('/setup/complete', {
      public_url: settings.publicUrl,
      payout_day: settings.payoutDay,
    });
    return toCompanySettings(dto);
  },
});
