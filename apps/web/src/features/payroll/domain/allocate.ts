// SPDX-License-Identifier: AGPL-3.0-or-later
import { Zatoshi } from '../../../shared/domain/money';

export type ShortagePolicy = 'full-by-priority' | 'partial';

export type PeriodStatus =
  | 'draft'
  | 'pending_approval'
  | 'approved'
  | 'returned'
  | 'executing'
  | 'paid';

export interface PayrollLine {
  id: string;
  employeeNick: string;
  znsName?: string;
  priority: number;
  payoutWindow: string;
  fiatSalary: number;
  fiatCurrency: string;
  amount: Zatoshi;
  addressVerified: boolean;
}

export interface PayrollPeriod {
  id: string;
  title: string; // e.g. "December 2026 (Dec 1–31)"
  preparedBy: string;
  submittedAt: string;
  status: PeriodStatus;
  policy: ShortagePolicy;
  usdPerZec: number;
  rateSource: string;
  accountBalance: Zatoshi;
  lines: PayrollLine[];
  adminComment?: string;
}

export interface AllocatedLine extends PayrollLine {
  now: Zatoshi;
  later: Zatoshi;
}

export function allocatePayrollLines(
  lines: PayrollLine[],
  balance: Zatoshi,
  policy: ShortagePolicy,
): {
  allocated: AllocatedLine[];
  totalNeeded: Zatoshi;
  totalNow: Zatoshi;
  totalLater: Zatoshi;
  shortage: Zatoshi;
} {
  let left = balance;
  const sorted = [...lines].sort((a, b) => a.priority - b.priority);

  const allocated: AllocatedLine[] = sorted.map((line) => {
    if (!line.addressVerified) {
      return { ...line, now: 0n, later: line.amount };
    }
    const now =
      policy === 'partial'
        ? line.amount < left
          ? line.amount
          : left
        : line.amount <= left
          ? line.amount
          : 0n;
    left -= now;
    return { ...line, now, later: line.amount - now };
  });

  const totalNeeded = allocated.reduce((acc, l) => acc + l.amount, 0n);
  const totalNow = allocated.reduce((acc, l) => acc + l.now, 0n);
  const totalLater = totalNeeded - totalNow;
  const shortage = totalNeeded > balance ? totalNeeded - balance : 0n;

  return { allocated, totalNeeded, totalNow, totalLater, shortage };
}