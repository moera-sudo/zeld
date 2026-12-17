// SPDX-License-Identifier: AGPL-3.0-or-later
// Steps of the first-run wizard and the data of each step.
import { Currency } from '../../../shared/domain/types';

// The server decides which step is open
export type SetupStep = 'company' | 'wallet' | 'seed_confirmation' | 'settings' | 'completed';

export interface SetupStatus {
  step: SetupStep;
  network: string;
}

export interface NewCompany {
  setupCode: string;
  companyName: string;
  currency: Currency;
  timezone: string;
  login: string;
  password: string;
}

export interface CreatedWallet {
  // !Critically dangerous: the seed phrase, never store or log it
  seedPhrase: string[];
  birthdayHeight: number;
}

export interface WalletImport {
  seedPhrase: string;
  password: string;
  birthdayHeight: number | null;
}

// Position of a word, starting from 1, and the word itself
export type SeedWords = Record<number, string>;

export interface PayoutSettings {
  publicUrl: string;
  payoutDay: number;
}
