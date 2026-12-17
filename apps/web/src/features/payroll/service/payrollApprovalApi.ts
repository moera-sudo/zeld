// SPDX-License-Identifier: AGPL-3.0-or-later
import { HttpClient } from '../../../shared/http/httpClient';
import { PayrollApprovalGateway } from '../application/ports';
import { PayrollPeriod, PeriodStatus, ShortagePolicy } from '../domain/allocate';

interface PayrollPeriodDto {
  id: string;
  title: string;
  prepared_by: string;
  submitted_at: string;
  status: PeriodStatus;
  policy: ShortagePolicy;
  usd_per_zec: number;
  rate_source: string;
  account_balance_zatoshi: string;
  admin_comment?: string;
  lines: {
    id: string;
    employee_nick: string;
    zns_name?: string;
    priority: number;
    payout_window: string;
    fiat_salary: number;
    fiat_currency: string;
    amount_zatoshi: string;
    address_verified: boolean;
  }[];
}

export const payrollApprovalApi = (http: HttpClient): PayrollApprovalGateway => ({
  listForApproval: async (): Promise<PayrollPeriod[]> => {
    const list = await http.get<PayrollPeriodDto[]>('/admin/approvals');
    return list.map((p) => ({
      id: p.id,
      title: p.title,
      preparedBy: p.prepared_by,
      submittedAt: p.submitted_at,
      status: p.status,
      policy: p.policy,
      usdPerZec: p.usd_per_zec,
      rateSource: p.rate_source,
      accountBalance: BigInt(p.account_balance_zatoshi),
      adminComment: p.admin_comment,
      lines: p.lines.map((l) => ({
        id: l.id,
        employeeNick: l.employee_nick,
        znsName: l.zns_name,
        priority: l.priority,
        payoutWindow: l.payout_window,
        fiatSalary: l.fiat_salary,
        fiatCurrency: l.fiat_currency,
        amount: BigInt(l.amount_zatoshi),
        addressVerified: l.address_verified,
      })),
    }));
  },

  approvePeriod: (periodId, password) =>
    http.post(`/admin/approvals/${periodId}/approve`, { password }),

  returnPeriod: (periodId, comment) =>
    http.post(`/admin/approvals/${periodId}/return`, { comment }),
});