import { AnimatePresence, motion } from 'framer-motion'

import { getOrgBrand } from '@/shared/assets/logo'
import { useBrandTab } from '@/shared/hooks/useBrandTab'
import { useAuthStore } from '@/shared/store/authStore'
import { useUiStore } from '@/shared/store/uiStore'
import { sectionForRole, type Section } from '@/shared/types'
import { cn } from '@/shared/utils/cn'

import { SkipLink } from '@/shared/components/SkipLink'

import { AnimatedOutlet } from './AnimatedOutlet'
import { SidebarContent } from './Sidebar'
import { Topbar } from './Topbar'

/** App shell for the authority and admin modules: sidebar + topbar + content. */
export function DashboardLayout() {
  const role = useAuthStore((s) => s.user?.role)
  const organization = useAuthStore((s) => s.user?.organization)
  const section: Section = role ? sectionForRole(role) : 'authority'
  const orgBrand = section === 'authority' ? getOrgBrand(organization) : null
  useBrandTab('Dashboard', orgBrand?.favicon ?? '/dashboard-logo.png')
  const collapsed = useUiStore((s) => s.sidebarCollapsed)
  const mobileOpen = useUiStore((s) => s.mobileSidebarOpen)
  const setMobileOpen = useUiStore((s) => s.setMobileSidebarOpen)

  return (
    <div className="min-h-screen bg-background">
      <SkipLink />
      {/* Desktop sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 hidden border-r border-border bg-card transition-[width] duration-200 lg:block',
          collapsed ? 'w-[72px]' : 'w-64',
        )}
      >
        <SidebarContent section={section} />
      </aside>

      {/* Mobile drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div
              className="fixed inset-0 z-40 bg-foreground/40 backdrop-blur-sm lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              aria-hidden="true"
            />
            <motion.aside
              className="fixed inset-y-0 left-0 z-50 w-64 border-r border-border bg-card lg:hidden"
              initial={{ x: '-100%' }}
              animate={{ x: 0 }}
              exit={{ x: '-100%' }}
              transition={{ type: 'tween', duration: 0.2, ease: 'easeOut' }}
            >
              <SidebarContent section={section} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Content column */}
      <div className={cn('transition-[padding] duration-200', collapsed ? 'lg:pl-[72px]' : 'lg:pl-64')}>
        <Topbar />
        <main id="main-content" tabIndex={-1} className="mx-auto w-full max-w-7xl px-4 py-6 outline-none sm:px-6 lg:px-8">
          <AnimatedOutlet />
        </main>
      </div>
    </div>
  )
}
