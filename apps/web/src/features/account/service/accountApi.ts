// SPDX-License-Identifier: AGPL-3.0-or-later
// Company account endpoints of the Zeld API.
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
