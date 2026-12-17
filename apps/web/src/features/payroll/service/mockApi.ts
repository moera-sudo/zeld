// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../shared/domain/types';
import { PayrollApprovalGateway } from '../application/ports';
import { PayrollPeriod } from '../domain/allocate';

const delay = (ms = 350) => new Promise((r) => setTimeout(r, ms));

let mockPeriods: PayrollPeriod[] = [
  {
    id: 'per-2026-12',
    title: 'December 2026 (Dec 1–31)',
    preparedBy: 'Aigul Serikova (Accountant)',
    submittedAt: '2026-12-16T15:10:00Z',
    status: 'pending_approval',
    policy: 'full-by-priority',
    usdPerZec: 300,
    rateSource: 'CoinGecko',
    accountBalance: 7_000_000_000n, // 70.00 TAZ
    lines: [
      {
        id: 'l-1',
        employeeNick: 'Aigerim',
        znsName: 'aigerim.zec',
        priority: 1,
        payoutWindow: 'Dec 25, 10:00',
        fiatSalary: 15000,
        fiatCurrency: 'USD',
        amount: 5_000_000_000n, // 50.00 TAZ
        addressVerified: true,
      },
      {
        id: 'l-2',
        employeeNick: 'Timur',
        znsName: 'timur.zec',
        priority: 2,
        payoutWindow: 'Dec 25, 10:00',
        fiatSalary: 7500,
        fiatCurrency: 'USD',
        amount: 2_500_000_000n, // 25.00 TAZ
        addressVerified: true,
      },
      {
        id: 'l-3',
        employeeNick: 'Daniyar',
        znsName: 'daniyar.zec',
        priority: 3,
        payoutWindow: 'Dec 25, 10:00',
        fiatSalary: 7500,
        fiatCurrency: 'USD',
        amount: 2_500_000_000n, // 25.00 TAZ
        addressVerified: true,
      },
    ],
  },
];

export const payrollApprovalMock = (): PayrollApprovalGateway => ({
  listForApproval: async () => {
    await delay(250);
    return mockPeriods.map((p) => ({ ...p }));
  },
  approvePeriod: async (periodId, password) => {
    await delay(450);
    if (password !== 'AdminPassword123!') {
      throw new DomainError('INVALID_PASSWORD', 'Incorrect password — spending key not unlocked');
    }
    mockPeriods = mockPeriods.map((p) =>
      p.id === periodId ? { ...p, status: 'approved', adminComment: undefined } : p,
    );
  },
  returnPeriod: async (periodId, comment) => {
    await delay(300);
    mockPeriods = mockPeriods.map((p) =>
      p.id === periodId ? { ...p, status: 'returned', adminComment: comment } : p,
    );
  },
});