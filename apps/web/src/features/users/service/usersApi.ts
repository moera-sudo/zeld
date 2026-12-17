// SPDX-License-Identifier: AGPL-3.0-or-later
import { HttpClient } from '../../../shared/http/httpClient';
import { UsersGateway } from '../application/ports';
import { AccountantUser, StaffInviteLink } from '../domain/userTypes';

export const usersApi = (http: HttpClient): UsersGateway => ({
  listAccountants: () => http.get<AccountantUser[]>('/admin/users'),
  createAccountantInvite: (name) =>
    http.post<StaffInviteLink>('/admin/users/invite', { name, role: 'accountant' }),
  resetAccess: (userId) =>
    http.post<StaffInviteLink>(`/admin/users/${userId}/reset-access`),
  setDisabled: (userId, disabled) =>
    http.post<void>(`/admin/users/${userId}/${disabled ? 'disable' : 'enable'}`),
});