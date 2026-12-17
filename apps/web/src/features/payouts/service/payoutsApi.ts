// SPDX-License-Identifier: AGPL-3.0-or-later
// Payout endpoints of the Zeld API.
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { PayoutsGateway } from '../application/ports';
import { Payout, PayoutStatus } from '../domain/payoutTypes';

interface PayoutDto {
  id: string;
  employee_id: string;
  kind: Payout['kind'];
  status: PayoutStatus;
  error_code: string | null;
  amount_zat: number;
  fiat_amount: string;
  currency: Currency;
  txid: string | null;
  attempt: number;
  created_at: string;
}

const toPayout = (dto: PayoutDto): Payout => ({
  id: dto.id,
  employeeId: dto.employee_id,
  kind: dto.kind,
  status: dto.status,
  errorCode: dto.error_code,
  amount: BigInt(dto.amount_zat),
  fiatAmount: dto.fiat_amount,
  currency: dto.currency,
  txid: dto.txid,
  attempt: dto.attempt,
  createdAt: dto.created_at,
});

export const payoutsApi = (http: HttpClient): PayoutsGateway => ({
  listPayouts: async ({ status, employeeId }) => {
    const query = new URLSearchParams();
    if (status) query.set('status', status);
    if (employeeId) query.set('employee_id', employeeId);
    const search = query.toString();
    return (await http.get<PayoutDto[]>(`/payouts${search ? `?${search}` : ''}`)).map(toPayout);
  },

  retryPayout: async (payoutId) => toPayout(await http.post<PayoutDto>(`/payouts/${payoutId}/retry`)),
});
