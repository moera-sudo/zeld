// SPDX-License-Identifier: AGPL-3.0-or-later
// Company settings, the network state and the form rules.
import { z } from 'zod';
import { Currency } from '../../../shared/domain/types';

export interface CompanySettings {
  companyName: string;
  currency: Currency;
  timezone: string;
  publicUrl: string | null;
  payoutDay: number;
}
export type SettingsChanges = Partial<{
  companyName: string;
  timezone: string;
  publicUrl: string;
  payoutDay: number;
}>;

export type ConnectionProblem = 'unreachable' | 'certificate' | 'not_zeld';

export interface AddressCheck {
  publicUrl: string;
  reachable: boolean;
  problem: ConnectionProblem | null;
  https: boolean;
  localOnly: boolean;
}

export interface NetworkConnection {
  connected: boolean;
  network: string;
  synced: boolean;
  chainHeight: number;
  scannedHeight: number;
}

// 28 is the last day that every month has
export const MAX_PAYOUT_DAY = 28;

export const companyNameSchema = z
  .string()
  .trim()
  .min(1, 'Enter the company name')
  .max(200, 'At most 200 characters');

export const publicUrlSchema = z
  .string()
  .trim()
  .max(255, 'At most 255 characters')
  .regex(/^https?:\/\/[^\s/?#@]+\/?$/i, 'Use http:// or https:// and a host, without a path');

export const payoutDaySchema = z.number().int().min(1).max(MAX_PAYOUT_DAY);

export function getBrowserTimezone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
}

export function listTimezones(current: string): string[] {
  return [...new Set(['UTC', current, ...Intl.supportedValuesOf('timeZone')])].sort();
}
