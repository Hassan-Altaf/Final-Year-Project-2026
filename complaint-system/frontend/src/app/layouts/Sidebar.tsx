import {
  BarChart3,
  Building2,
  FileText,
  HardHat,
  History,
  LayoutDashboard,
  type LucideIcon,
  Map,
  ScrollText,
  Users,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'

import { LogoWordmark } from '@/shared/assets/logo'
import { useAuthStore } from '@/shared/store/authStore'
import { useUiStore } from '@/shared/store/uiStore'
import type { Section } from '@/shared/types'
import { cn } from '@/shared/utils/cn'

interface NavItem {
  label: string
  to: string
  icon: LucideIcon
}

const AUTHORITY_NAV: NavItem[] = [
  { label: 'Dashboard', to: '/authority', icon: LayoutDashboard },
  { label: 'Complaints', to: '/authority/complaints', icon: FileText },
  { label: 'Priority Map', to: '/authority/map', icon: Map },
  { label: 'Analytics', to: '/authority/analytics', icon: BarChart3 },
]

const FIELD_NAV: NavItem[] = [
  { label: 'My assignments', to: '/authority/field', icon: HardHat },
  { label: 'Complaints', to: '/authority/complaints', icon: FileText },
]

const NAV: Record<Section, NavItem[]> = {
  authority: AUTHORITY_NAV,
  admin: [
    { label: 'Overview', to: '/admin', icon: LayoutDashboard },
    { label: 'Organizations', to: '/admin/organizations', icon: Building2 },
    { label: 'Accounts & Teams', to: '/admin/accounts', icon: Users },
    { label: 'Knowledge Base', to: '/admin/knowledge', icon: ScrollText },
    { label: 'Logs', to: '/admin/logs', icon: History },
  ],
}

export function SidebarContent({ section }: { section: Section }) {
  const collapsed = useUiStore((s) => s.sidebarCollapsed)
  const setMobileOpen = useUiStore((s) => s.setMobileSidebarOpen)
  const role = useAuthStore((s) => s.user?.role)
  const organization = useAuthStore((s) => s.user?.organization)
  const items = section === 'authority' && role === 'FIELD_TEAM' ? FIELD_NAV : NAV[section]

  return (
    <div className="flex h-full flex-col">
      <div className={cn('flex h-16 items-center border-b border-border px-4', collapsed && 'justify-center')}>
        {collapsed ? (
          <LogoWordmark className="[&>div]:hidden" organization={section === 'authority' ? organization : undefined} />
        ) : (
          <LogoWordmark
            subtitle={section === 'admin' ? 'Administration' : 'Authority'}
            organization={section === 'authority' ? organization : undefined}
          />
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === `/${section}`}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                collapsed && 'justify-center px-2',
                isActive
                  ? 'bg-primary/10 text-primary'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
              )
            }
            title={collapsed ? item.label : undefined}
          >
            <item.icon className="h-5 w-5 shrink-0" aria-hidden="true" />
            {!collapsed && <span className="truncate">{item.label}</span>}
          </NavLink>
        ))}
      </nav>

      {!collapsed && section === 'admin' && (
        <div className="border-t border-border p-4 text-xs text-muted-foreground">
          <p className="font-medium text-foreground">Preview</p>
          <p className="mt-0.5">Some admin tools are stubs until later phases.</p>
        </div>
      )}
    </div>
  )
}
