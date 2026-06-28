import { AnimatePresence } from 'framer-motion'
import { useLocation, useOutlet } from 'react-router-dom'

import { PageTransition } from '@/shared/components/PageTransition'

/** Renders the routed child with an exit/enter transition keyed by pathname. */
export function AnimatedOutlet() {
  const location = useLocation()
  const outlet = useOutlet()

  return (
    <AnimatePresence mode="wait" initial={false}>
      <PageTransition key={location.pathname}>{outlet}</PageTransition>
    </AnimatePresence>
  )
}
