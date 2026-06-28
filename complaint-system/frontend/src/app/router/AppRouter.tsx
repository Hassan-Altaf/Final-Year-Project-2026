import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import { Spinner } from '@/design-system/primitives'

import { DashboardLayout } from '../layouts/DashboardLayout'
import { PublicLayout } from '../layouts/PublicLayout'
import { NotFound } from './NotFound'
import { ProtectedRoute } from './ProtectedRoute'

// Login stays eager (it's the entry point for unauthenticated users); every other
// page is lazy-loaded so heavy deps (Leaflet map, charts, dashboards) ship as
// separate route chunks and stay out of the initial bundle.
import { LoginPage } from '@/modules/auth/pages/LoginPage'
import { ForgotPasswordPage } from '@/modules/auth/pages/ForgotPasswordPage'
import { ResetPasswordPage } from '@/modules/auth/pages/ResetPasswordPage'

const named = <T extends Record<string, unknown>, K extends keyof T>(loader: () => Promise<T>, key: K) =>
  lazy(() => loader().then((m) => ({ default: m[key] as React.ComponentType })))

// Citizen
const CitizenHome = named(() => import('@/modules/citizen/pages/CitizenHome'), 'CitizenHome')
const ChatPage = named(() => import('@/modules/citizen/pages/ChatPage'), 'ChatPage')
const TrackPage = named(() => import('@/modules/citizen/pages/TrackPage'), 'TrackPage')
const MyComplaintsPage = named(() => import('@/modules/citizen/pages/MyComplaintsPage'), 'MyComplaintsPage')
// Authority
const DashboardPage = named(() => import('@/modules/authority/pages/DashboardPage'), 'DashboardPage')
const InboxPage = named(() => import('@/modules/authority/pages/InboxPage'), 'InboxPage')
const MapPage = named(() => import('@/modules/authority/pages/MapPage'), 'MapPage')
const AnalyticsPage = named(() => import('@/modules/authority/pages/AnalyticsPage'), 'AnalyticsPage')
const FieldAssignmentsPage = named(() => import('@/modules/authority/pages/FieldAssignmentsPage'), 'FieldAssignmentsPage')
// Admin
const AdminOverviewPage = named(() => import('@/modules/admin/pages/AdminOverviewPage'), 'AdminOverviewPage')
const OrganizationsPage = named(() => import('@/modules/admin/pages/OrganizationsPage'), 'OrganizationsPage')
const AccountsPage = named(() => import('@/modules/admin/pages/AccountsPage'), 'AccountsPage')
const KnowledgeBasePage = named(() => import('@/modules/admin/pages/KnowledgeBasePage'), 'KnowledgeBasePage')
const LogsPage = named(() => import('@/modules/admin/pages/LogsPage'), 'LogsPage')

function RouteFallback() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center" role="status" aria-label="Loading">
      <Spinner size="lg" />
    </div>
  )
}

/**
 * Role-based routing. Pages are lazy-loaded behind a Suspense fallback.
 *  /            → citizen portal
 *  /citizen     → public chatbot module (PublicLayout)
 *  /login       → real sign-in (auth-service)
 *  /authority/* → DashboardLayout, requires AUTHORITY_OFFICER or FIELD_TEAM
 *  /admin/*     → DashboardLayout, requires ADMIN
 */
export function AppRouter() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route path="/" element={<Navigate to="/citizen" replace />} />

        <Route element={<PublicLayout />}>
          <Route path="/citizen" element={<CitizenHome />} />
          <Route path="/citizen/chat" element={<ChatPage />} />
          <Route path="/citizen/track" element={<TrackPage />} />
          <Route path="/citizen/my-complaints" element={<MyComplaintsPage />} />
        </Route>

        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />

        <Route element={<ProtectedRoute allow={['AUTHORITY_OFFICER', 'FIELD_TEAM']} />}>
          <Route element={<DashboardLayout />}>
            <Route path="/authority" element={<DashboardPage />} />
            <Route path="/authority/complaints" element={<InboxPage />} />
            <Route path="/authority/map" element={<MapPage />} />
            <Route path="/authority/analytics" element={<AnalyticsPage />} />
            <Route path="/authority/field" element={<FieldAssignmentsPage />} />
          </Route>
        </Route>

        <Route element={<ProtectedRoute allow={['ADMIN']} />}>
          <Route element={<DashboardLayout />}>
            <Route path="/admin" element={<AdminOverviewPage />} />
            <Route path="/admin/organizations" element={<OrganizationsPage />} />
            <Route path="/admin/accounts" element={<AccountsPage />} />
            <Route path="/admin/knowledge" element={<KnowledgeBasePage />} />
            <Route path="/admin/logs" element={<LogsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  )
}
