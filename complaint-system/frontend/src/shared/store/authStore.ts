import { create } from 'zustand'
import { persist } from 'zustand/middleware'

import type { User } from '@/shared/types'

/**
 * Authentication state. Kept pure (no API imports) so the API client can read
 * tokens without an import cycle. Login/refresh/logout orchestration lives in
 * `shared/api/auth.ts` and the client interceptor, which call these setters.
 *
 * Tokens are persisted to localStorage. Access tokens are short-lived (8h) and
 * refresh tokens are server-side-revocable, which is the standard trade-off for
 * an SPA without an httpOnly-cookie backend.
 */
interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean

  setSession: (params: { user?: User; accessToken: string; refreshToken?: string }) => void
  setUser: (user: User) => void
  clear: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,

      setSession: ({ user, accessToken, refreshToken }) =>
        set({
          accessToken,
          refreshToken: refreshToken ?? get().refreshToken,
          user: user ?? get().user,
          isAuthenticated: true,
        }),

      setUser: (user) => set({ user }),

      clear: () =>
        set({ user: null, accessToken: null, refreshToken: null, isAuthenticated: false }),
    }),
    { name: 'cs-auth' },
  ),
)
