// SPDX-License-Identifier: AGPL-3.0-or-later
export type StaffStatus = 'active' | 'invited' | 'disabled';

export interface AccountantUser {
  id: string;
  name: string;
  login?: string;
  role: 'accountant';
  status: StaffStatus;
  createdAt: string; // ISO
}

export interface StaffInviteLink {
  userId: string;
  name: string;
  inviteUrl: string;
  expiresAt: string; // ISO
}