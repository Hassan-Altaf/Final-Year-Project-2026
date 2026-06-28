import { Star } from 'lucide-react'
import { useState } from 'react'

import { cn } from '@/shared/utils/cn'

interface Props {
  value: number
  onChange?: (n: number) => void
  readOnly?: boolean
}

/** Accessible 1–5 star rating. Read-only mode just displays the score. */
export function StarRating({ value, onChange, readOnly }: Props) {
  const [hover, setHover] = useState(0)
  const active = hover || value
  return (
    <div className="flex gap-1" role={readOnly ? 'img' : 'radiogroup'} aria-label={`Rating: ${value} of 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          type="button"
          key={n}
          disabled={readOnly}
          role={readOnly ? undefined : 'radio'}
          aria-checked={!readOnly ? value === n : undefined}
          aria-label={`${n} star${n > 1 ? 's' : ''}`}
          onMouseEnter={() => !readOnly && setHover(n)}
          onMouseLeave={() => !readOnly && setHover(0)}
          onClick={() => onChange?.(n)}
          className={cn(
            'rounded transition-transform focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            !readOnly && 'hover:scale-110',
            readOnly && 'cursor-default',
          )}
        >
          <Star className={cn('h-7 w-7', n <= active ? 'fill-warning text-warning' : 'text-muted-foreground')} />
        </button>
      ))}
    </div>
  )
}
