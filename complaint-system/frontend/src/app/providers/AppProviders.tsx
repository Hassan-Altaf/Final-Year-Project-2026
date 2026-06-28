import { QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { BrowserRouter } from 'react-router-dom'

import { ThemeProvider } from '@/design-system/theme/ThemeProvider'
import { ToastProvider } from '@/design-system/primitives'
import { queryClient } from '@/shared/api/queryClient'
import { ErrorBoundary } from '@/shared/components/ErrorBoundary'

/** Composes all global providers in the correct order. */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <ToastProvider>
            <BrowserRouter>{children}</BrowserRouter>
          </ToastProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  )
}
