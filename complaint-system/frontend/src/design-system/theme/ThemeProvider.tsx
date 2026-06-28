import { useEffect, type ReactNode } from 'react'

import { resolveTheme, useThemeStore } from '@/shared/store/themeStore'

/**
 * Applies the selected theme to <html> by toggling the `.dark` class (which
 * swaps the CSS-variable tokens). Reacts to store changes and, when in "system"
 * mode, to OS preference changes. Render once near the app root.
 */
export function ThemeProvider({ children }: { children: ReactNode }) {
  const mode = useThemeStore((s) => s.mode)

  useEffect(() => {
    const root = document.documentElement

    const apply = () => {
      const resolved = resolveTheme(mode)
      root.classList.toggle('dark', resolved === 'dark')
      root.style.colorScheme = resolved
    }

    apply()

    if (mode === 'system') {
      const media = window.matchMedia('(prefers-color-scheme: dark)')
      media.addEventListener('change', apply)
      return () => media.removeEventListener('change', apply)
    }
  }, [mode])

  return <>{children}</>
}
