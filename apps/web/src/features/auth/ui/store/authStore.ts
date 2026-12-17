// SPDX-License-Identifier: AGPL-3.0-or-later
// The signed-in user and the access token.
import { create } from 'zustand';
import { AuthUser } from '../../../../shared/domain/types';
import { SessionStore } from '../../application/ports';

interface AuthState {
  user: AuthUser | null;
  // **Important: kept in memory only, never in localStorage or sessionStorage
  accessToken: string | null;
}

export const useAuthStore = create<AuthState>(() => ({ user: null, accessToken: null }));

export const sessionStore: SessionStore = {
  getUser: () => useAuthStore.getState().user,
  save: (user, accessToken) => useAuthStore.setState({ user, accessToken }),
  clear: () => useAuthStore.setState({ user: null, accessToken: null }),
};

export function setCompanyName(companyName: string): void {
  useAuthStore.setState(({ user }) => ({ user: user && { ...user, companyName } }));
}
