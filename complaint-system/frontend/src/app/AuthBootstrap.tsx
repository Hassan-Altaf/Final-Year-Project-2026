import { useEffect } from 'react'

import { fetchMe } from '@/shared/api/auth'
import { useAuthStore } from '@/shared/store/authStore'

/**
 * On first load, if a persisted session exists, revalidate it against the
 * backend (`/me`). If the token is invalid and cannot be refreshed, the API
 * client clears the session and redirects to /login. Renders nothing.
 */
export function AuthBootstrap() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)

  useEffect(() => {
    if (isAuthenticated) {
      // Errors are handled by the client interceptor (refresh / logout).
      fetchMe().catch(() => undefined)
    }
    // Run once on mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return null
}
