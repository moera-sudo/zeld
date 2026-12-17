// SPDX-License-Identifier: AGPL-3.0-or-later
import { create } from 'zustand';
import { AuthUser } from '../../../../shared/domain/types';

interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
  // **Important: never put the password or seed in localStorage — memory only
  setSession: (user: AuthUser, token: string) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  accessToken: null,
  setSession: (user, accessToken) => set({ user, accessToken }),
  clearSession: () => set({ user: null, accessToken: null }),
}));