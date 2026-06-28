import { cn } from '@/shared/utils/cn'

const sizes = {
  sm: 'h-4 w-4 border-2',
  md: 'h-5 w-5 border-2',
  lg: 'h-8 w-8 border-[3px]',
} as const

export interface SpinnerProps {
  size?: keyof typeof sizes
  className?: string
  /** Accessible label; defaults to "Loading". */
  label?: string
}

/** Indeterminate loading spinner. */
export function Spinner({ size = 'md', className, label = 'Loading' }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label={label}
      className={cn(
        'inline-block animate-spin rounded-full border-current border-t-transparent',
        'text-muted-foreground',
        sizes[size],
        className,
      )}
    />
  )
}
