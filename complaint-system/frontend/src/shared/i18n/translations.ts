import type { AppLanguage } from '@/shared/store/langStore'

const dict = {
  en: {
    'nav.home': 'Home',
    'nav.how': 'How it works',
    'nav.orgs': 'Organizations',
    'nav.track': 'Track Complaint',
    'nav.help': 'Help',
    'nav.my': 'My Complaints',
    'nav.signin': 'Authority Sign in',
    'lang.en': 'English',
    'lang.ur': 'Roman Urdu',
    'inbox.title': 'Complaints inbox',
    'inbox.export': 'Export CSV',
    'inbox.bulk': 'Update status',
    'analytics.title': 'Analytics',
    'analytics.export': 'Export report',
    'field.title': 'My assignments',
    'notif.title': 'Notifications',
    'notif.empty': 'No recent notifications',
    'my.title': 'My Complaints',
    'my.empty': 'No saved complaints yet',
    'my.add': 'Track a new complaint',
    'login.forgot': 'Forgot password?',
    'login.mfa': 'Enter 6-digit code',
    'forgot.title': 'Forgot password',
    'reset.title': 'Reset password',
  },
  ur: {
    'nav.home': 'Home',
    'nav.how': 'Kaise kaam karta hai',
    'nav.orgs': 'Organizations',
    'nav.track': 'Shikayat track karein',
    'nav.help': 'Madad',
    'nav.my': 'Meri shikayatein',
    'nav.signin': 'Authority Sign in',
    'lang.en': 'English',
    'lang.ur': 'Roman Urdu',
    'inbox.title': 'Shikayat inbox',
    'inbox.export': 'CSV export',
    'inbox.bulk': 'Status update',
    'analytics.title': 'Analytics',
    'analytics.export': 'Report export',
    'field.title': 'Meri assignments',
    'notif.title': 'Notifications',
    'notif.empty': 'Koi notification nahi',
    'my.title': 'Meri shikayatein',
    'my.empty': 'Abhi koi shikayat save nahi',
    'my.add': 'Nayi shikayat track karein',
    'login.forgot': 'Password bhool gaye?',
    'login.mfa': '6-digit code enter karein',
    'forgot.title': 'Password reset',
    'reset.title': 'Naya password',
  },
} as const

export type TranslationKey = keyof typeof dict.en

export function t(key: TranslationKey, lang: AppLanguage): string {
  return dict[lang][key] ?? dict.en[key]
}
