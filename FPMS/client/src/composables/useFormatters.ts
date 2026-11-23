import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { currentLocale, type Locale } from '@/i18n'

/** Arabic UI with Latin digits, Gregorian calendar and Arabic month names. */
export const INTL_LOCALES: Record<Locale, string> = {
  ar: 'ar-EG-u-nu-latn',
  en: 'en-US',
}

export function intlLocale(locale: Locale = currentLocale()): string {
  return INTL_LOCALES[locale]
}

type DateInput = string | number | Date | null | undefined

function toDate(value: DateInput): Date | null {
  if (value === null || value === undefined || value === '') return null
  const date = value instanceof Date ? value : new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

/** Arabic month names read better than the numeric CLDR "medium" pattern. */
const DATE_OPTIONS: Intl.DateTimeFormatOptions = {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
}

export function formatDate(
  value: DateInput,
  options: Intl.DateTimeFormatOptions = DATE_OPTIONS,
  locale: Locale = currentLocale(),
): string {
  const date = toDate(value)
  if (!date) return '—'
  return new Intl.DateTimeFormat(intlLocale(locale), {
    calendar: 'gregory',
    numberingSystem: 'latn',
    ...options,
  }).format(date)
}

export function formatDateTime(
  value: DateInput,
  options: Intl.DateTimeFormatOptions = {
    ...DATE_OPTIONS,
    hour: '2-digit',
    minute: '2-digit',
  },
  locale: Locale = currentLocale(),
): string {
  return formatDate(value, options, locale)
}

export function formatTime(
  value: DateInput,
  options: Intl.DateTimeFormatOptions = { hour: '2-digit', minute: '2-digit' },
  locale: Locale = currentLocale(),
): string {
  return formatDate(value, options, locale)
}

export function formatNumber(
  value: number | string | null | undefined,
  options: Intl.NumberFormatOptions = {},
  locale: Locale = currentLocale(),
): string {
  const numeric = typeof value === 'string' ? Number(value) : value
  if (numeric === null || numeric === undefined || Number.isNaN(numeric)) return '—'
  return new Intl.NumberFormat(intlLocale(locale), {
    numberingSystem: 'latn',
    ...options,
  }).format(numeric)
}

export function formatCurrency(
  value: number | string | null | undefined,
  currency = 'USD',
  locale: Locale = currentLocale(),
): string {
  return formatNumber(value, { style: 'currency', currency }, locale)
}

export function formatPercent(
  value: number | string | null | undefined,
  maximumFractionDigits = 0,
  locale: Locale = currentLocale(),
): string {
  return formatNumber(value, { style: 'percent', maximumFractionDigits }, locale)
}

/** Reactive helpers for templates: they follow the active locale automatically. */
export function useFormatters() {
  const { locale } = useI18n()
  const lang = computed<Locale>(() => (locale.value === 'ar' ? 'ar' : 'en'))

  return {
    locale: lang,
    intlLocale: computed(() => intlLocale(lang.value)),
    date: (value: DateInput, options?: Intl.DateTimeFormatOptions) =>
      formatDate(value, options, lang.value),
    dateTime: (value: DateInput, options?: Intl.DateTimeFormatOptions) =>
      formatDateTime(value, options, lang.value),
    time: (value: DateInput, options?: Intl.DateTimeFormatOptions) =>
      formatTime(value, options, lang.value),
    number: (value: number | string | null | undefined, options?: Intl.NumberFormatOptions) =>
      formatNumber(value, options, lang.value),
    currency: (value: number | string | null | undefined, currency = 'USD') =>
      formatCurrency(value, currency, lang.value),
    percent: (value: number | string | null | undefined, maximumFractionDigits = 0) =>
      formatPercent(value, maximumFractionDigits, lang.value),
  }
}
