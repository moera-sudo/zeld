// SPDX-License-Identifier: AGPL-3.0-or-later
// Company settings endpoints of the Zeld API.
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { SettingsGateway } from '../application/ports';
import { CompanySettings, ConnectionProblem } from '../domain/settingsTypes';

export interface CompanySettingsDto {
  company_name: string;
  currency: Currency;
  timezone: string;
  public_url: string | null;
  payout_day: number;
}

interface AddressCheckDto {
  public_url: string;
  reachable: boolean;
  problem: ConnectionProblem | null;
  https: boolean;
  local_only: boolean;
}

interface ConnectionDto {
  connected: boolean;
  network: string;
  synced: boolean;
  chain_height: number;
  scanned_height: number;
}

export const toCompanySettings = (dto: CompanySettingsDto): CompanySettings => ({
  companyName: dto.company_name,
  currency: dto.currency,
  timezone: dto.timezone,
  publicUrl: dto.public_url,
  payoutDay: dto.payout_day,
});

export const settingsApi = (http: HttpClient): SettingsGateway => ({
  getSettings: async () => toCompanySettings(await http.get<CompanySettingsDto>('/settings')),

  updateSettings: async (changes) => {
    // JSON skips undefined values, so the API changes only the passed fields
    const dto = await http.patch<CompanySettingsDto>('/settings', {
      company_name: changes.companyName,
      timezone: changes.timezone,
      public_url: changes.publicUrl,
      payout_day: changes.payoutDay,
    });
    return toCompanySettings(dto);
  },

  checkAddress: async (publicUrl) => {
    const dto = await http.post<AddressCheckDto>('/settings/check-url', { public_url: publicUrl });
    return {
      publicUrl: dto.public_url,
      reachable: dto.reachable,
      problem: dto.problem,
      https: dto.https,
      localOnly: dto.local_only,
    };
  },

  getConnection: async () => {
    const dto = await http.get<ConnectionDto>('/setup/connection');
    return {
      connected: dto.connected,
      network: dto.network,
      synced: dto.synced,
      chainHeight: dto.chain_height,
      scannedHeight: dto.scanned_height,
    };
  },
});
