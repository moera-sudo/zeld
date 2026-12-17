// SPDX-License-Identifier: AGPL-3.0-or-later
export type Role = 'accountant' | 'employee';

export type Currency = 'USD' | 'KZT';

export interface AuthUser {
  id: string;
  login: string;
  role: Role;
  companyName: string;
}

export interface DomainErrorDetails {
  status?: number;
  // Messages of invalid fields by field name, e.g. { login: '...' }
  fields?: Record<string, string>;
  retryAfterSeconds?: number;
}

export class DomainError extends Error {
  public readonly code: string;
  public readonly status?: number;
  public readonly fields: Record<string, string>;
  public readonly retryAfterSeconds?: number;

  constructor(code: string, message?: string, details: DomainErrorDetails = {}) {
    super(message ?? code);
    this.name = 'DomainError';
    this.code = code;
    this.status = details.status;
    this.fields = details.fields ?? {};
    this.retryAfterSeconds = details.retryAfterSeconds;
  }
}
