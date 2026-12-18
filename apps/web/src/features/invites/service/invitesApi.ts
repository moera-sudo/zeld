// SPDX-License-Identifier: AGPL-3.0-or-later
// Public invitation endpoints of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import { TokenDto } from '../../auth';
import { InvitesGateway } from '../application/ports';
import { InvitePurpose } from '../domain/inviteTypes';

interface StartedInviteDto {
  registration_token: string;
  purpose: InvitePurpose;
  company_name: string;
  login: string | null;
  expires_in: number;
}

// Nobody is signed in yet, so the requests go without a token
const PUBLIC = { token: null };

export const invitesApi = (http: HttpClient): InvitesGateway => ({
  start: async (token) => {
    const dto = await http.post<StartedInviteDto>('/invites/start', { token }, PUBLIC);
    return {
      registrationToken: dto.registration_token,
      purpose: dto.purpose,
      companyName: dto.company_name,
      login: dto.login,
    };
  },

  register: async ({ registrationToken, login, password }) => {
    const body = { registration_token: registrationToken, login, password };
    return (await http.post<TokenDto>('/invites/register', body, PUBLIC)).access_token;
  },

  resetPassword: async (registrationToken, password) => {
    const body = { registration_token: registrationToken, password };
    return (await http.post<TokenDto>('/invites/reset-password', body, PUBLIC)).access_token;
  },
});
