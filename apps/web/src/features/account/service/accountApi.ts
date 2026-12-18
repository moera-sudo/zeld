// SPDX-License-Identifier: AGPL-3.0-or-later
// Company account endpoints of the Zeld API.
import { Problem } from '../../../shared/domain/problem';
import { HttpClient } from '../../../shared/http/httpClient';
import { AccountGateway } from '../application/ports';

interface AccountDto {
  spendable_zat: number;
  pending_zat: number;
  locked: boolean;
  connected: boolean;
  synced: boolean;
  chain_height: number;
  scanned_height: number;
}

interface HealthDto {
  ok: boolean;
  wallet_reachable: boolean;
  locked: boolean | null;
  spendable_zat: number | null;
  pending_zat: number | null;
  waiting_payouts: number;
  waiting_payouts_zat: number;
  shortfall_zat: number;
  problems: Problem[];
}

const toZatoshi = (value: number | null) => (value === null ? null : BigInt(value));

interface AddressDto {
  address: string;
  payment_uri: string;
}

export const accountApi = (http: HttpClient): AccountGateway => ({
  getAccount: async () => {
    const dto = await http.get<AccountDto>('/account');
    return {
      spendable: BigInt(dto.spendable_zat),
      pending: BigInt(dto.pending_zat),
      locked: dto.locked,
      connected: dto.connected,
      synced: dto.synced,
      chainHeight: dto.chain_height,
      scannedHeight: dto.scanned_height,
    };
  },

  getHealth: async () => {
    const dto = await http.get<HealthDto>('/account/health');
    return {
      ok: dto.ok,
      walletReachable: dto.wallet_reachable,
      locked: dto.locked,
      spendable: toZatoshi(dto.spendable_zat),
      pending: toZatoshi(dto.pending_zat),
      waitingPayouts: dto.waiting_payouts,
      waitingAmount: BigInt(dto.waiting_payouts_zat),
      shortfall: BigInt(dto.shortfall_zat),
      problems: dto.problems,
    };
  },

  getAddress: async () => {
    const dto = await http.get<AddressDto>('/account/address');
    return { address: dto.address, paymentUri: dto.payment_uri };
  },

  createPaymentLink: async ({ amount, memo }) => {
    // The amount stays below 2^53, so a JSON number keeps it exact
    const dto = await http.post<{ payment_uri: string }>('/account/payment-link', {
      amount_zat: Number(amount),
      memo,
    });
    return dto.payment_uri;
  },

  unlock: (walletPassword) => http.post<void>('/account/unlock', { password: walletPassword }),

  lock: () => http.post<void>('/account/lock'),
});
