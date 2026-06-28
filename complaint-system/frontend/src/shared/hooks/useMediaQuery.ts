import { useEffect, useState } from 'react'

/** Reactively track a CSS media query. */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window === 'undefined') return false
    return window.matchMedia(query).matches
  })

  useEffect(() => {
    const media = window.matchMedia(query)
    const onChange = () => setMatches(media.matches)
    onChange()
    media.addEventListener('change', onChange)
    return () => media.removeEventListener('change', onChange)
  }, [query])

  return matches
}

/** True on large screens (lg ≥ 1024px) — used to switch sidebar behavior. */
export function useIsDesktop(): boolean {
  return useMediaQuery('(min-width: 1024px)')
}
