import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type AppLanguage = 'en' | 'ur'

interface LangState {
  lang: AppLanguage
  setLang: (lang: AppLanguage) => void
  toggle: () => void
}

export const useLangStore = create<LangState>()(
  persist(
    (set, get) => ({
      lang: 'en',
      setLang: (lang) => set({ lang }),
      toggle: () => set({ lang: get().lang === 'en' ? 'ur' : 'en' }),
    }),
    { name: 'cs-lang' },
  ),
)
