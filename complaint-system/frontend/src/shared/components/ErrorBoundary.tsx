import { Component, type ErrorInfo, type ReactNode } from 'react'

import { ErrorState } from '@/design-system/primitives'

interface Props {
  children: ReactNode
  fallback?: ReactNode
}
interface State {
  hasError: boolean
  error?: Error
}

/** Catches render-time errors anywhere below it and shows a recoverable panel. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Phase 1: log to console. Later phases can forward to a monitoring service.
    console.error('Uncaught error:', error, info.componentStack)
  }

  handleReset = (): void => {
    this.setState({ hasError: false, error: undefined })
  }

  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback
      return (
        <div className="flex min-h-[60vh] items-center justify-center p-6">
          <ErrorState
            title="Application error"
            description={this.state.error?.message ?? 'An unexpected error occurred.'}
            onRetry={this.handleReset}
            retryLabel="Reload section"
            className="w-full max-w-md"
          />
        </div>
      )
    }
    return this.props.children
  }
}
