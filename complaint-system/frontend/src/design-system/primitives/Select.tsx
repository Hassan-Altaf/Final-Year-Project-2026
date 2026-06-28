import { ChevronDown } from 'lucide-react'
import { forwardRef, useId, type ReactNode, type SelectHTMLAttributes } from 'react'

import { cn } from '@/shared/utils/cn'

import { describedBy, Field } from './Field'

export interface SelectOption {
  label: string
  value: string
  disabled?: boolean
}

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  label?: ReactNode
  hint?: ReactNode
  error?: ReactNode
  /** Options to render; alternatively pass <option> children. */
  options?: SelectOption[]
  placeholder?: string
}

/**
 * Styled native <select> — accessible by default, robust across devices.
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ className, id, label, hint, error, options, placeholder, required, children, ...props }, ref) => {
    const reactId = useId()
    const fieldId = id ?? reactId

    const control = (
      <div className="relative">
        <select
          ref={ref}
          id={fieldId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy(fieldId, hint, error)}
          className={cn(
            'flex h-10 w-full appearance-none rounded-md border bg-background pl-3 pr-9 text-sm',
            'text-foreground transition-colors focus-visible:outline-none focus-visible:ring-2',
            'focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background',
            'disabled:cursor-not-allowed disabled:opacity-50',
            error ? 'border-danger focus-visible:ring-danger' : 'border-input',
            className,
          )}
          {...props}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options
            ? options.map((opt) => (
                <option key={opt.value} value={opt.value} disabled={opt.disabled}>
                  {opt.label}
                </option>
              ))
            : children}
        </select>
        <ChevronDown
          className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
          aria-hidden="true"
        />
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
Select.displayName = 'Select'
