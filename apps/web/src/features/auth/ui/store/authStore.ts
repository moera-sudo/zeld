import { create } from 'zustand';
import { AuthUser } from '../../../../shared/domain/types';

interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
  // Пароль и seed не кладём в localStorage — только в оперативной памяти
  setSession: (user: AuthUser, token: string) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  accessToken: null,
  setSession: (user, accessToken) => set({ user, accessToken }),
  clearSession: () => set({ user: null, accessToken: null }),
}));