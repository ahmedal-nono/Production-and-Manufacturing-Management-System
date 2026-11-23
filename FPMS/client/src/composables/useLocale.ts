import axios from 'axios'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { adminApiUrl } from '@/api'
import {
  DEFAULT_LOCALE,
  LOCALE_STORAGE_KEY,
  i18n,
  isLocale,
  readStoredLocale,
  setDocumentLanguage,
  type Locale,
} from '@/i18n'
import { useUserStore } from '@/stores/user'
import { syncDocumentTitle } from '@/router'

/** Applies a locale to vue-i18n, <html> and the device cache. */
export function applyLocale(locale: Locale) {
  i18n.global.locale.value = locale
  setDocumentLanguage(locale)
  syncDocumentTitle()
  try {
    localStorage.setItem(LOCALE_STORAGE_KEY, locale)
  } catch {
    /* storage can be unavailable in private mode */
  }
}

/** Runs before the first render so the direction never flips after paint. */
export function initLocale() {
  applyLocale(readStoredLocale() ?? DEFAULT_LOCALE)
}

export function useLocale() {
  const { locale } = useI18n()
  const userStore = useUserStore()

  const current = computed<Locale>(() => (isLocale(locale.value) ? locale.value : DEFAULT_LOCALE))
  const isRtl = computed(() => current.value === 'ar')

  /**
   * Changes the language immediately, then mirrors the choice to the signed-in
   * user profile. Persisting is best-effort: a failed PATCH must not undo the
   * switch the user just made.
   */
  async function setLocale(next: Locale, options: { persist?: boolean } = {}) {
    applyLocale(next)

    if (options.persist === false) return
    const user = userStore.user
    if (!userStore.isAuthenticated || !user) return
    if (user.preferred_language === next) return

    user.preferred_language = next

    try {
      await axios.patch(`${adminApiUrl}/users/me/`, { preferred_language: next })
    } catch {
      /* offline or read-only session: keep the local choice */
    }
  }

  function toggleLocale() {
    return setLocale(current.value === 'ar' ? 'en' : 'ar')
  }

  /** Called after sign-in so the profile preference wins over the device cache. */
  function applyUserPreference() {
    const preferred = userStore.user?.preferred_language
    if (isLocale(preferred) && preferred !== current.value) {
      applyLocale(preferred)
    }
  }

  return { locale: current, isRtl, setLocale, toggleLocale, applyUserPreference }
}
