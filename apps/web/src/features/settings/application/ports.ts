// SPDX-License-Identifier: AGPL-3.0-or-later
// What the settings feature needs from the API.
import {
  AddressCheck,
  CompanySettings,
  NetworkConnection,
  SettingsChanges,
} from '../domain/settingsTypes';

export interface SettingsGateway {
  getSettings(): Promise<CompanySettings>;
  updateSettings(changes: SettingsChanges): Promise<CompanySettings>;
  checkAddress(publicUrl: string): Promise<AddressCheck>;
  getConnection(): Promise<NetworkConnection>;
}
