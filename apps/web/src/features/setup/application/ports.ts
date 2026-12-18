// SPDX-License-Identifier: AGPL-3.0-or-later
// What the setup wizard needs from the API.
import { CompanySettings } from '../../settings';
import {
  CreatedWallet,
  NewCompany,
  PayoutSettings,
  SeedWords,
  SetupStatus,
  WalletImport,
} from '../domain/setupTypes';

export interface SetupGateway {
  getStatus(): Promise<SetupStatus>;
  // Returns an access token, the accountant is signed in right away
  createCompany(company: NewCompany): Promise<string>;
  createWallet(password: string): Promise<CreatedWallet>;
  confirmSeed(words: SeedWords): Promise<void>;
  importWallet(wallet: WalletImport): Promise<void>;
  complete(settings: PayoutSettings): Promise<CompanySettings>;
}
