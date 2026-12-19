// SPDX-License-Identifier: AGPL-3.0-or-later
// Employee and invite endpoints of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import { UsersGateway } from '../application/ports';
import { CompanyUser, Dismissal, InviteLink, UserProfile, UserStatus } from '../domain/userTypes';

interface EmployeeDto {
  id: string;
  full_name: string;
  nickname: string | null;
  job_title: string | null;
  status: UserStatus;
  created_at: string;
}

interface DismissalDto {
  employee: EmployeeDto;
  cancelled_payouts: number;
  payouts_in_flight: number;
}

interface InviteDto {
  url: string;
  purpose: InviteLink['purpose'];
  expires_at: string;
}

const PATH = '/team/employees';

const toUser = (dto: EmployeeDto): CompanyUser => ({
  id: dto.id,
  name: dto.full_name,
  nickname: dto.nickname,
  jobTitle: dto.job_title,
  status: dto.status,
  createdAt: dto.created_at,
});

const toBody = (profile: UserProfile) => ({
  full_name: profile.name,
  nickname: profile.nickname,
  job_title: profile.jobTitle,
});

export const usersApi = (http: HttpClient): UsersGateway => ({
  listUsers: async (status) => {
    const query = status ? `?status=${status}` : '';
    return (await http.get<EmployeeDto[]>(`${PATH}${query}`)).map(toUser);
  },

  createUser: async (profile) => toUser(await http.post<EmployeeDto>(PATH, toBody(profile))),

  updateUser: async (userId, profile) =>
    toUser(await http.patch<EmployeeDto>(`${PATH}/${userId}`, toBody(profile))),

  createInvite: async (userId) => {
    const dto = await http.post<InviteDto>(`${PATH}/${userId}/invite`);
    return { url: dto.url, purpose: dto.purpose, expiresAt: dto.expires_at };
  },

  setPaused: async (userId, isPaused) => {
    await http.post(`${PATH}/${userId}/${isPaused ? 'pause' : 'resume'}`);
  },

  dismissUser: async (userId): Promise<Dismissal> => {
    const dto = await http.post<DismissalDto>(`${PATH}/${userId}/dismiss`);
    return { cancelledPayouts: dto.cancelled_payouts, payoutsInFlight: dto.payouts_in_flight };
  },

  restoreUser: async (userId) => {
    await http.post(`${PATH}/${userId}/restore`);
  },
});
