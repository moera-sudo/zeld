// SPDX-License-Identifier: AGPL-3.0-or-later
// Employee cabinet endpoints of the Zeld API.
import { hasCode } from '../../../shared/domain/errors';
import { HttpClient } from '../../../shared/http/httpClient';
import { EmployeeGateway } from '../application/ports';
import { AddressStatus, EmployeeStatus, PayoutAddress } from '../domain/employeeTypes';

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
});
