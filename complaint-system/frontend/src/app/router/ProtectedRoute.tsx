import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { ErrorState } from '@/design-system/primitives'
import { useAuthStore } from '@/shared/store/authStore'
import { ROLE_LABELS, type UserRole } from '@/shared/types'

/**
 * Route guard. Not signed in → redirect to /login (remembering the target).
 * Signed in with the wrong role → 403 panel.
 */
export function ProtectedRoute({ allow }: { allow: UserRole[] }) {
  const location = useLocation()
  const { isAuthenticated, user } = useAuthStore()

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (!allow.includes(user.role)) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center p-6">
        <ErrorState
          title="403 — Access denied"
          description={`Your role (${ROLE_LABELS[user.role]}) cannot view this area.`}
          className="w-full max-w-md"
        />
      </div>
    )
  }

  return <Outlet />
}
