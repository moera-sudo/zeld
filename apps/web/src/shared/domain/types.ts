// SPDX-License-Identifier: AGPL-3.0-or-later
export type Role = 'admin' | 'accountant' | 'employee';

export type NetworkType = 'testnet' | 'mainnet';

export type CurrencyCode = 'USD' | 'KZT' | 'ZEC';

export type RateSource = 'coingecko' | 'manual';

export interface AuthUser {
  id: string;
  login: string;
  name: string;
  role: Role;
  companyName: string;
}

export class DomainError extends Error {
  public readonly code: string;

  constructor(code: string, message?: string) {
    super(message ?? code);
    this.name = 'DomainError';
    this.code = code;
  }
}