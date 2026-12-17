// SPDX-License-Identifier: AGPL-3.0-or-later
import { UsersGateway } from '../application/ports';
import { AccountantUser, StaffInviteLink } from '../domain/userTypes';

const delay = (ms = 300) => new Promise((r) => setTimeout(r, ms));

let mockUsers: AccountantUser[] = [
  {
    id: 'acc-1',
    name: 'Aigul Serikova',
    login: 'accountant',
    role: 'accountant',
    status: 'active',
    createdAt: '2026-12-01T10:00:00Z',
  },
  {
    id: 'acc-2',
    name: 'Damir Kassymov',
    role: 'accountant',
    status: 'invited',
    createdAt: '2026-12-15T14:20:00Z',
  },
];

function makeInvite(userId: string, name: string): StaffInviteLink {
  const token = Math.random().toString(36).slice(2, 6) + '-' + Math.random().toString(36).slice(2, 6);
  return {
    userId,
    name,
    inviteUrl: `${window.location.origin}/join-staff/${token}`,
    expiresAt: new Date(Date.now() + 5 * 60 * 1000).toISOString(),
  };
}

export const usersMock = (): UsersGateway => ({
  listAccountants: async () => {
    await delay(200);
    return [...mockUsers];
  },

  createAccountantInvite: async (name) => {
    await delay(350);
    const id = `acc-${Date.now()}`;
    mockUsers = [
      {
        id,
        name,
        role: 'accountant',
        status: 'invited',
        createdAt: new Date().toISOString(),
      },
      ...mockUsers,
    ];
    return makeInvite(id, name);
  },

  resetAccess: async (userId) => {
    await delay(300);
    const target = mockUsers.find((u) => u.id === userId);
    mockUsers = mockUsers.map((u) =>
      u.id === userId ? { ...u, status: 'invited' } : u,
    );
    return makeInvite(userId, target?.name ?? 'Accountant');
  },

  setDisabled: async (userId, disabled) => {
    await delay(250);
    mockUsers = mockUsers.map((u) =>
      u.id === userId ? { ...u, status: disabled ? 'disabled' : 'active' } : u,
    );
  },
});