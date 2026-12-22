import { create } from 'zustand';
import { AuthUser, api } from '@/services/api';

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  isHydrated: boolean;
  setSession: (token: string, user: AuthUser) => void;
  logout: () => void;
  hydrate: () => Promise<void>;
}

const initialToken = typeof window !== 'undefined' ? localStorage.getItem('sti_token') : null;
const initialUserRaw = typeof window !== 'undefined' ? localStorage.getItem('sti_user') : null;
let initialUser: AuthUser | null = null;
try {
  initialUser = initialUserRaw ? JSON.parse(initialUserRaw) : null;
} catch {
  initialUser = null;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: initialToken,
  user: initialUser,
  isHydrated: false,

  setSession: (token, user) => {
    localStorage.setItem('sti_token', token);
    localStorage.setItem('sti_user', JSON.stringify(user));
    set({ token, user, isHydrated: true });
  },

  logout: () => {
    localStorage.removeItem('sti_token');
    localStorage.removeItem('sti_user');
    set({ token: null, user: null, isHydrated: true });
  },

  hydrate: async () => {
    const token = localStorage.getItem('sti_token');
    if (!token) {
      set({ token: null, user: null, isHydrated: true });
      return;
    }
    try {
      const me = await api.get<AuthUser>('/auth/me');
      localStorage.setItem('sti_user', JSON.stringify(me));
      set({ token, user: me, isHydrated: true });
    } catch {
      localStorage.removeItem('sti_token');
      localStorage.removeItem('sti_user');
      set({ token: null, user: null, isHydrated: true });
    }
  },
}));
