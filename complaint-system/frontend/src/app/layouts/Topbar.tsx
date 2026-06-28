import { LogOut, Menu, Monitor, Moon, PanelLeft, PanelLeftClose, Sun } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import { Avatar, Badge, Button } from '@/design-system/primitives'
import { logout as logoutRequest } from '@/shared/api/auth'
import { LanguageSwitcher } from '@/shared/components/LanguageSwitcher'
import { NotificationBell } from '@/shared/components/NotificationBell'
import { useAuthStore } from '@/shared/store/authStore'
import { useThemeStore } from '@/shared/store/themeStore'
import { useUiStore } from '@/shared/store/uiStore'
import { ROLE_LABELS } from '@/shared/types'

function ThemeToggle() {
  const { mode, toggle } = useThemeStore()
  const Icon = mode === 'dark' ? Moon : mode === 'light' ? Sun : Monitor
  return (
    <Button variant="ghost" size="icon" onClick={toggle} aria-label={`Theme: ${mode}. Click to change.`} title={`Theme: ${mode}`}>
      <Icon className="h-5 w-5" />
    </Button>
  )
}

export function Topbar() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const { sidebarCollapsed, toggleSidebar, setMobileSidebarOpen } = useUiStore()

  const onLogout = async () => {
    await logoutRequest()
    navigate('/login', { replace: true })
  }

  return (
    <header className="sticky top-0 z-40 flex h-16 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur">
      <Button
        variant="ghost"
        size="icon"
        className="lg:hidden"
        onClick={() => setMobileSidebarOpen(true)}
        aria-label="Open navigation"
      >
        <Menu className="h-5 w-5" />
      </Button>

      <Button
        variant="ghost"
        size="icon"
        className="hidden lg:inline-flex"
        onClick={toggleSidebar}
        aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {sidebarCollapsed ? <PanelLeft className="h-5 w-5" /> : <PanelLeftClose className="h-5 w-5" />}
      </Button>

      <div className="flex-1" />

      <LanguageSwitcher />
      <NotificationBell />
      <ThemeToggle />

      <div className="flex items-center gap-3 border-l border-border pl-3">
        <div className="hidden text-right sm:block">
          <div className="text-sm font-medium leading-tight">{user?.name}</div>
          <div className="flex items-center justify-end gap-1.5 text-xs text-muted-foreground">
            <span>{user ? ROLE_LABELS[user.role] : ''}</span>
            {user?.organization && (
              <Badge variant="primary" size="sm">
                {user.organization}
              </Badge>
            )}
          </div>
        </div>
        <Avatar name={user?.name ?? 'User'} size="sm" />
        <Button variant="ghost" size="icon" aria-label="Sign out" title="Sign out" onClick={onLogout}>
          <LogOut className="h-5 w-5" />
        </Button>
      </div>
    </header>
  )
}
