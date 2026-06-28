import { LogIn, Menu, Moon, Sun, X } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'

import { CrestLogo } from '@/shared/assets/logo'
import { SkipLink } from '@/shared/components/SkipLink'
import { useBrandTab } from '@/shared/hooks/useBrandTab'
import { resolveTheme, useThemeStore } from '@/shared/store/themeStore'
import { cn } from '@/shared/utils/cn'

import { AnimatedOutlet } from './AnimatedOutlet'

const NAV = [
  { label: 'Home', to: '/citizen', exact: true },
  { label: 'How it works', to: '/citizen#how-it-works' },
  { label: 'Organizations', to: '/citizen#organizations' },
  { label: 'Track Complaint', to: '/citizen/track' },
]

/** Public citizen module shell: a clean white branded header + content + footer. */
export function PublicLayout() {
  const { mode, toggle } = useThemeStore()
  const { pathname, hash } = useLocation()
  useBrandTab('Citizen Portal', '/logo.png')
  const isDark = resolveTheme(mode) === 'dark'
  const [mobileOpen, setMobileOpen] = useState(false)

  // App-style screens (chat & track) open as a clean full page — no global header/footer.
  const isChat = pathname === '/citizen/chat'
  const fullScreen = isChat || pathname.startsWith('/citizen/track')

  const isActive = (item: (typeof NAV)[number]) => {
    if (item.to.includes('#')) return false
    if (item.exact) return pathname === '/citizen' && !hash
    return pathname.startsWith(item.to)
  }

  if (fullScreen) {
    return (
      <div className="min-h-screen bg-background">
        <SkipLink />
        <main id="main-content" tabIndex={-1} className="outline-none">
          <div className={cn('mx-auto w-full', isChat ? 'max-w-3xl px-2 py-3 sm:px-4' : 'max-w-5xl px-4 py-6 sm:px-6')}>
            <AnimatedOutlet />
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <SkipLink />

      {/* Header — clean white, blends with the light hero */}
      <header className="sticky top-0 z-40 border-b border-border bg-card/90 text-foreground backdrop-blur">
        <div className="mx-auto flex h-16 w-full max-w-7xl items-center gap-4 px-4 sm:px-6 lg:px-8">
          {/* Brand */}
          <Link to="/citizen" className="flex shrink-0 items-center gap-2.5 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <CrestLogo className="h-9 w-9 shrink-0" />
            <span className="leading-tight">
              <span className="block whitespace-nowrap text-base font-bold">Citizen Portal</span>
              <span className="hidden whitespace-nowrap text-[11px] text-muted-foreground sm:block">Smart Complaints. Better Services.</span>
            </span>
          </Link>

          {/* Nav (desktop) */}
          <nav className="mx-auto hidden items-center gap-5 lg:flex xl:gap-7">
            {NAV.map((item) =>
              item.to.includes('#') ? (
                <Link key={item.label} to={item.to} className="whitespace-nowrap text-sm font-medium text-muted-foreground transition-colors hover:text-foreground">
                  {item.label}
                </Link>
              ) : (
                <NavLink key={item.label} to={item.to}
                  className={cn('whitespace-nowrap text-sm font-medium transition-colors hover:text-foreground', isActive(item) ? 'text-primary' : 'text-muted-foreground')}>
                  <span className="relative">
                    {item.label}
                    {isActive(item) && <span className="absolute -bottom-1.5 left-0 right-0 h-0.5 rounded-full bg-primary" />}
                  </span>
                </NavLink>
              ),
            )}
          </nav>

          <div className="ml-auto flex shrink-0 items-center gap-1.5 sm:gap-2">
            {/* theme toggle — day / night pill switch */}
            <button
              onClick={toggle}
              role="switch"
              aria-checked={isDark}
              aria-label={isDark ? 'Switch to day mode' : 'Switch to night mode'}
              title={isDark ? 'Night mode' : 'Day mode'}
              className={cn(
                'relative inline-flex h-7 w-12 shrink-0 items-center rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                isDark ? 'bg-slate-700' : 'bg-amber-400/80',
              )}
            >
              <Sun className={cn('absolute left-1.5 h-3.5 w-3.5 transition-opacity', isDark ? 'opacity-0' : 'text-white opacity-100')} />
              <Moon className={cn('absolute right-1.5 h-3.5 w-3.5 transition-opacity', isDark ? 'text-slate-200 opacity-100' : 'opacity-0')} />
              <span className={cn('relative z-10 flex h-5 w-5 items-center justify-center rounded-full bg-white text-slate-700 shadow transition-transform', isDark ? 'translate-x-6' : 'translate-x-1')}>
                {isDark ? <Moon className="h-3 w-3" /> : <Sun className="h-3 w-3 text-amber-500" />}
              </span>
            </button>
            <Link
              to="/login"
              className="group inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full bg-gradient-to-r from-[#2563EB] to-[#3B82F6] px-5 py-2.5 text-sm font-semibold text-white shadow-md shadow-blue-500/25 transition-all duration-200 hover:from-[#1D4ED8] hover:to-[#2563EB] hover:shadow-lg hover:shadow-blue-500/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              <LogIn className="h-4 w-4 shrink-0" />
              <span className="hidden sm:inline">Sign in</span>
            </Link>

            {/* hamburger (mobile only) */}
            <button
              type="button"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
              aria-expanded={mobileOpen}
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border text-foreground transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring lg:hidden"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* mobile nav panel */}
        {mobileOpen && (
          <nav className="border-t border-border bg-card px-4 py-3 lg:hidden">
            <div className="mx-auto flex max-w-7xl flex-col gap-1">
              {NAV.map((item) => (
                <Link
                  key={item.label}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    'rounded-lg px-3 py-2.5 text-sm font-medium transition-colors hover:bg-muted',
                    isActive(item) ? 'text-primary' : 'text-foreground',
                  )}
                >
                  {item.label}
                </Link>
              ))}
            </div>
          </nav>
        )}
      </header>

      <main id="main-content" tabIndex={-1} className="flex-1 outline-none">
        <div className="mx-auto w-full max-w-6xl px-4 pb-8 pt-4 sm:px-6">
          <AnimatedOutlet />
        </div>
      </main>

    </div>
  )
}
