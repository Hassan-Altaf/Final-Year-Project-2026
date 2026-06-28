import { useEffect } from 'react'

/** Sets the browser tab title and favicon for the current section. */
export function useBrandTab(title: string, faviconHref: string) {
  useEffect(() => {
    document.title = title

    let link = document.querySelector<HTMLLinkElement>('link[rel="icon"]')
    if (!link) {
      link = document.createElement('link')
      link.rel = 'icon'
      document.head.appendChild(link)
    }
    link.type = 'image/png'
    link.href = faviconHref
  }, [title, faviconHref])
}
