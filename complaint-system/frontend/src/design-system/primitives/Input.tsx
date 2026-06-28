import { forwardRef, useId, type InputHTMLAttributes, type ReactNode } from 'react'

import { cn } from '@/shared/utils/cn'

import { describedBy, Field } from './Field'

export interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label?: ReactNode
  hint?: ReactNode
  error?: ReactNode
  leftIcon?: ReactNode
  rightIcon?: ReactNode
}

const baseControl =
  'flex h-10 w-full rounded-md border bg-background px-3 py-2 text-sm text-foreground ' +
  'placeholder:text-muted-foreground transition-colors ' +
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 ' +
  'focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50'

/** Text input with label, hint, error and optional icons. */
export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, id, label, hint, error, leftIcon, rightIcon, required, ...props }, ref) => {
    const reactId = useId()
    const fieldId = id ?? reactId

    const control = (
      <div className="relative">
        {leftIcon && (
          <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground">
            {leftIcon}
          </span>
        )}
        <input
          ref={ref}
          id={fieldId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy(fieldId, hint, error)}
          className={cn(
            baseControl,
            error ? 'border-danger focus-visible:ring-danger' : 'border-input',
            leftIcon && 'pl-9',
            rightIcon && 'pr-9',
            className,
          )}
          {...props}
        />
        {rightIcon && (
          <span className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground">
            {rightIcon}
          </span>
        )}
      </div>
    )

    if (!label && !hint && !error) return control

    return (
      <Field id={fieldId} label={label} hint={hint} error={error} required={required}>
        {control}
      </Field>
    )
  },
)
Input.displayName = 'Input'
