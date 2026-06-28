import { Languages } from 'lucide-react'

import { Button } from '@/design-system/primitives'
import { t } from '@/shared/i18n/translations'
import { useLangStore } from '@/shared/store/langStore'

export function LanguageSwitcher() {
  const { lang, toggle } = useLangStore()
  return (
    <Button variant="ghost" size="sm" onClick={toggle} aria-label="Switch language" title={lang === 'en' ? t('lang.ur', lang) : t('lang.en', lang)}>
      <Languages className="h-4 w-4" />
      <span className="hidden text-xs font-medium sm:inline">{lang === 'en' ? 'EN' : 'UR'}</span>
    </Button>
  )
}
