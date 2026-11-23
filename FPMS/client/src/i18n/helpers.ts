import { currentLocale, hasMessage, translate, type Locale } from './index'

/** "In Progress" → "in_progress", "Not Started" → "not_started". */
export function slugifyEnum(value: string): string {
  return value
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
}

/**
 * Translates a stored enum value (status, priority, severity…) without changing
 * the value itself. Unknown values fall back to the raw label so custom data is
 * never hidden.
 */
export function enumLabel(group: string, value?: string | null): string {
  if (value === null || value === undefined || value === '') return ''
  const key = `enums.${group}.${slugifyEnum(String(value))}`
  return hasMessage(key) ? translate(key) : String(value)
}

/** Role names are stored as keys or display labels; both resolve to the same key. */
export function roleLabel(value?: string | null): string {
  if (!value) return ''
  const key = `roles.${slugifyEnum(value)}`
  return hasMessage(key) ? translate(key) : String(value)
}

export interface LocalizedPair {
  en?: string | null
  ar?: string | null
}

/**
 * Single-language display with a fallback: Arabic users see the Arabic text when
 * present, otherwise English; English users see the reverse.
 */
export function pickLocalized(en?: string | null, ar?: string | null, locale: Locale = currentLocale()): string {
  const primary = locale === 'ar' ? ar : en
  const secondary = locale === 'ar' ? en : ar
  const value = primary?.trim() ? primary : secondary
  return value ?? ''
}

/**
 * Which side is missing while the other has content. `null` means either both
 * are filled or both are empty (nothing worth flagging).
 */
export function missingTranslation(en?: string | null, ar?: string | null): 'en' | 'ar' | null {
  const hasEn = Boolean(en?.trim())
  const hasAr = Boolean(ar?.trim())
  if (hasEn === hasAr) return null
  return hasEn ? 'ar' : 'en'
}

export function languageName(locale: Locale): string {
  return translate(locale === 'ar' ? 'language.arabic' : 'language.english')
}
