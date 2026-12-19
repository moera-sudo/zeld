// SPDX-License-Identifier: AGPL-3.0-or-later
// Payout endpoints of the Zeld API.
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { PayoutsGateway } from '../application/ports';
import { Payout, PayoutStatus } from '../domain/payoutTypes';

interface PayoutDto {
  id: string;
  employee_id: string;
  kind: Payout['kind'];
  status: PayoutStatus;
  problem: Problem | null;
  amount_zat: number;
  network_fee_zat: number | null;
  fiat_amount: string;
  currency: Currency;
  rate: string;
  txid: string | null;
  attempt: number;
  created_at: string;
  sent_at: string | null;
  confirmed_at: string | null;
}

const toPayout = (dto: PayoutDto): Payout => ({
  id: dto.id,
  employeeId: dto.employee_id,
  kind: dto.kind,
  status: dto.status,
  problem: dto.problem,
  amount: BigInt(dto.amount_zat),
  networkFee: dto.network_fee_zat === null ? null : BigInt(dto.network_fee_zat),
  fiatAmount: dto.fiat_amount,
  currency: dto.currency,
  rate: dto.rate,
  txid: dto.txid,
  attempt: dto.attempt,
  createdAt: dto.created_at,
  sentAt: dto.sent_at,
  confirmedAt: dto.confirmed_at,
});

export const payoutsApi = (http: HttpClient): PayoutsGateway => ({
  listPayouts: async ({ status, employeeId }) => {
    const query = new URLSearchParams();
    if (status) query.set('status', status);
    if (employeeId) query.set('employee_id', employeeId);
    const search = query.toString();
    return (await http.get<PayoutDto[]>(`/payouts${search ? `?${search}` : ''}`)).map(toPayout);
  },

  retryPayout: async (payoutId) =>
    toPayout(await http.post<PayoutDto>(`/payouts/${payoutId}/retry`)),

  cancelPayout: async (payoutId) =>
    toPayout(await http.post<PayoutDto>(`/payouts/${payoutId}/cancel`)),
});
