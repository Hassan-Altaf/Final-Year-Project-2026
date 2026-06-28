import { AnimatePresence, motion } from 'framer-motion'
import { X } from 'lucide-react'
import {
  createContext,
  useContext,
  useEffect,
  useId,
  useRef,
  type KeyboardEvent,
  type ReactNode,
} from 'react'
import { createPortal } from 'react-dom'

import { cn } from '@/shared/utils/cn'

import { Button } from './Button'

interface DialogContextValue {
  onClose: () => void
  titleId: string
  descriptionId: string
}
const DialogContext = createContext<DialogContextValue | null>(null)

function useDialogContext(): DialogContextValue {
  const ctx = useContext(DialogContext)
  if (!ctx) throw new Error('Dialog sub-components must be used within <Dialog>')
  return ctx
}

const FOCUSABLE =
  'a[href],button:not([disabled]),textarea,input,select,[tabindex]:not([tabindex="-1"])'

export interface DialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  children: ReactNode
  /** Close when clicking the overlay (default true). */
  closeOnOverlayClick?: boolean
}

/** Accessible modal dialog: portal, focus trap, Escape to close, animated. */
export function Dialog({ open, onOpenChange, children, closeOnOverlayClick = true }: DialogProps) {
  const titleId = useId()
  const descriptionId = useId()
  const contentRef = useRef<HTMLDivElement>(null)
  const previouslyFocused = useRef<HTMLElement | null>(null)

  const onClose = () => onOpenChange(false)

  // Lock scroll + remember/restore focus while open.
  useEffect(() => {
    if (!open) return
    previouslyFocused.current = document.activeElement as HTMLElement
    const { overflow } = document.body.style
    document.body.style.overflow = 'hidden'

    // Focus the first focusable element (or the panel) once mounted.
    const id = window.setTimeout(() => {
      const root = contentRef.current
      if (!root) return
      const first = root.querySelector<HTMLElement>(FOCUSABLE)
      ;(first ?? root).focus()
    }, 0)

    return () => {
      window.clearTimeout(id)
      document.body.style.overflow = overflow
      previouslyFocused.current?.focus?.()
    }
  }, [open])

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      event.stopPropagation()
      onClose()
      return
    }
    if (event.key !== 'Tab') return
    // Simple focus trap.
    const root = contentRef.current
    if (!root) return
    const focusables = Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
      (el) => el.offsetParent !== null,
    )
    if (focusables.length === 0) return
    const first = focusables[0]
    const last = focusables[focusables.length - 1]
    const active = document.activeElement
    if (event.shiftKey && active === first) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && active === last) {
      event.preventDefault()
      first.focus()
    }
  }

  return createPortal(
    <AnimatePresence>
      {open && (
        <DialogContext.Provider value={{ onClose, titleId, descriptionId }}>
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              className="absolute inset-0 bg-foreground/40 backdrop-blur-sm"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.15 }}
              onClick={closeOnOverlayClick ? onClose : undefined}
              aria-hidden="true"
            />
            <motion.div
              ref={contentRef}
              role="dialog"
              aria-modal="true"
              aria-labelledby={titleId}
              aria-describedby={descriptionId}
              tabIndex={-1}
              onKeyDown={onKeyDown}
              className={cn(
                'relative z-10 w-full max-w-lg rounded-xl border border-border bg-card',
                'text-card-foreground shadow-elevated focus:outline-none',
              )}
              initial={{ opacity: 0, scale: 0.96, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: 8 }}
              transition={{ duration: 0.18, ease: 'easeOut' }}
            >
              {children}
            </motion.div>
          </div>
        </DialogContext.Provider>
      )}
    </AnimatePresence>,
    document.body,
  )
}

export function DialogHeader({ children, className }: { children: ReactNode; className?: string }) {
  const { onClose, titleId } = useDialogContext()
  return (
    <div className={cn('flex items-start justify-between gap-4 border-b border-border p-6', className)}>
      <div className="space-y-1" id={titleId}>
        {children}
      </div>
      <button
        type="button"
        onClick={onClose}
        aria-label="Close dialog"
        className="rounded-md p-1 text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <X className="h-5 w-5" />
      </button>
    </div>
  )
}

export function DialogTitle({ children, className }: { children: ReactNode; className?: string }) {
  return <h2 className={cn('text-lg font-semibold tracking-tight', className)}>{children}</h2>
}

export function DialogDescription({ children, className }: { children: ReactNode; className?: string }) {
  const { descriptionId } = useDialogContext()
  return (
    <p id={descriptionId} className={cn('text-sm text-muted-foreground', className)}>
      {children}
    </p>
  )
}

export function DialogBody({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn('p-6', className)}>{children}</div>
}

export function DialogFooter({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn('flex items-center justify-end gap-2 border-t border-border p-6', className)}>
      {children}
    </div>
  )
}

/** Convenience close button for footers. */
export function DialogClose({ children = 'Cancel' }: { children?: ReactNode }) {
  const { onClose } = useDialogContext()
  return (
    <Button variant="outline" onClick={onClose}>
      {children}
    </Button>
  )
}
