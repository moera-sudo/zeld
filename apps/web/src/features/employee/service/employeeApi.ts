// SPDX-License-Identifier: AGPL-3.0-or-later
// Employee cabinet endpoints of the Zeld API.
import { hasCode } from '../../../shared/domain/errors';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { EmployeeGateway } from '../application/ports';
import type { PayoutStatus } from '../../payouts';
import {
  AddressStatus,
  EmployeeStatus,
  MyPayout,
  PayoutAddress,
  ZnsBinding,
  ZnsStatus,
} from '../domain/employeeTypes';

interface ProfileDto {
  full_name: string;
  job_title: string | null;
  status: EmployeeStatus;
}

interface AddressDto {
  address: string;
  status: AddressStatus;
  code_expires_at: string;
  attempts_left: number;
  verified_at: string | null;
}

const toAddress = (dto: AddressDto): PayoutAddress => ({
  address: dto.address,
  status: dto.status,
  codeExpiresAt: dto.code_expires_at,
  attemptsLeft: dto.attempts_left,
  verifiedAt: dto.verified_at,
});

interface MyPayoutDto {
  id: string;
  kind: MyPayout['kind'];
  status: PayoutStatus;
  amount_zat: number;
  fiat_amount: string;
  currency: Currency;
  rate: string;
  txid: string | null;
  created_at: string;
  confirmed_at: string | null;
  problem: Problem | null;
}

interface ZnsDto {
  name: string;
  address: string | null;
  status: ZnsStatus;
  checked_at: string;
  problem: Problem | null;
}

const toPayout = (dto: MyPayoutDto): MyPayout => ({
  id: dto.id,
  kind: dto.kind,
  status: dto.status,
  amount: BigInt(dto.amount_zat),
  fiatAmount: dto.fiat_amount,
  currency: dto.currency,
  rate: dto.rate,
  txid: dto.txid,
  createdAt: dto.created_at,
  confirmedAt: dto.confirmed_at,
  problem: dto.problem,
});

const toZns = (dto: ZnsDto): ZnsBinding => ({
  name: dto.name,
  address: dto.address,
  status: dto.status,
  checkedAt: dto.checked_at,
  problem: dto.problem,
});

const ZNS = '/employee/zns';

export const employeeApi = (http: HttpClient): EmployeeGateway => ({
  getProfile: async () => {
    const dto = await http.get<ProfileDto>('/employee/me');
    return { fullName: dto.full_name, jobTitle: dto.job_title, status: dto.status };
  },

  getAddress: async () => {
    try {
      return toAddress(await http.get<AddressDto>('/employee/address'));
    } catch (error) {
      if (hasCode(error, 'address_not_found')) return null;
      throw error;
    }
  },

  addAddress: async (address) =>
    toAddress(await http.post<AddressDto>('/employee/address', { address })),

  confirmAddress: async (code) =>
    toAddress(await http.post<AddressDto>('/employee/address/confirm', { code })),

  listPayouts: async () => (await http.get<MyPayoutDto[]>('/employee/payouts')).map(toPayout),

  getZns: async () => {
    try {
      return toZns(await http.get<ZnsDto>(ZNS));
    } catch (error) {
      if (hasCode(error, 'zns_binding_not_found')) return null;
      throw error;
    }
  },

  linkZns: async (name) => toZns(await http.put<ZnsDto>(ZNS, { name })),

  reverifyZns: async () => toZns(await http.post<ZnsDto>(`${ZNS}/reverify`)),

  unlinkZns: () => http.delete<void>(ZNS),
});
