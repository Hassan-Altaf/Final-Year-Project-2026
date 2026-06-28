import { forwardRef, useId, type ReactNode, type TextareaHTMLAttributes } from 'react'

import { cn } from '@/shared/utils/cn'

import { describedBy, Field } from './Field'

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: ReactNode
  hint?: ReactNode
  error?: ReactNode
}

/** Multi-line text input with label, hint and error states. */
export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, id, label, hint, error, required, rows = 4, ...props }, ref) => {
    const reactId = useId()
    const fieldId = id ?? reactId

    const control = (
      <textarea
        ref={ref}
        id={fieldId}
        rows={rows}
        required={required}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fieldId, hint, error)}
        className={cn(
          'flex w-full rounded-md border bg-background px-3 py-2 text-sm text-foreground',
          'placeholder:text-muted-foreground transition-colors resize-y min-h-[80px]',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
          'focus-visible:ring-offset-2 focus-visible:ring-offset-background',
          'disabled:cursor-not-allowed disabled:opacity-50',
          error ? 'border-danger focus-visible:ring-danger' : 'border-input',
          className,
        )}
        {...props}
      />
    )

    if (!label && !hint && !error) return control

    return (
      <Field id={fieldId} label={label} hint={hint} error={error} required={required}>
        {control}
      </Field>
    )
  },
)
Textarea.displayName = 'Textarea'
