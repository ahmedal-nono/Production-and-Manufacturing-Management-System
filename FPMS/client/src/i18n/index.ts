import { createI18n } from 'vue-i18n'

import ar from './locales/ar.json'
import en from './locales/en.json'

export const SUPPORTED_LOCALES = ['ar', 'en'] as const
export type Locale = (typeof SUPPORTED_LOCALES)[number]

export const DEFAULT_LOCALE: Locale = 'ar'
export const LOCALE_STORAGE_KEY = 'fpms-lang'

type Dict = { [key: string]: string | Dict }

/**
 * Module dictionaries live next to their code (`i18n/modules/<module>.<lang>.json`)
 * so a feature can add keys without touching the shared files and two people can
 * translate different modules without merge conflicts.
 */
const moduleFiles = import.meta.glob<{ default: Dict }>('./modules/*.json', { eager: true })

function mergeDeep(target: Dict, source: Dict): Dict {
  for (const [key, value] of Object.entries(source)) {
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      const current = target[key]
      target[key] = mergeDeep(
        current && typeof current === 'object' && !Array.isArray(current)
          ? { ...(current as Dict) }
          : {},
        value as Dict,
      )
    } else {
      target[key] = value
    }
  }
  return target
}

function buildMessages(): Record<Locale, Dict> {
  const messages: Record<Locale, Dict> = {
    en: { ...en } as Dict,
    ar: { ...ar } as Dict,
  }

  for (const [path, mod] of Object.entries(moduleFiles)) {
    const match = path.match(/\.\/modules\/(.+)\.(en|ar)\.json$/)
    if (!match) continue
    const [, , lang] = match
    mergeDeep(messages[lang as Locale], mod.default)
  }

  return messages
}

export function isLocale(value: unknown): value is Locale {
  return typeof value === 'string' && (SUPPORTED_LOCALES as readonly string[]).includes(value)
}

/** Locale chosen on this device (used before the user profile is available). */
export function readStoredLocale(): Locale | null {
  try {
    const stored = localStorage.getItem(LOCALE_STORAGE_KEY)
    return isLocale(stored) ? stored : null
  } catch {
    return null
  }
}

export function setDocumentLanguage(locale: Locale) {
  if (typeof document === 'undefined') return
  document.documentElement.lang = locale
  document.documentElement.dir = locale === 'ar' ? 'rtl' : 'ltr'
  document.documentElement.dataset.locale = locale
}

export const i18n = createI18n<false>({
  legacy: false,
  locale: readStoredLocale() ?? DEFAULT_LOCALE,
  fallbackLocale: 'en',
  messages: buildMessages(),
  missingWarn: false,
  fallbackWarn: false,
})

export function translate(key: string, params?: Record<string, unknown>): string {
  const t = i18n.global.t as (key: string, params?: Record<string, unknown>) => string
  return params ? t(key, params) : t(key)
}

export function currentLocale(): Locale {
  return i18n.global.locale.value as Locale
}

export function hasMessage(key: string): boolean {
  return i18n.global.te(key)
}
