import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

/**
 * Keeps the active tab in the URL (`?tab=orders`) so module pages are
 * deep-linkable, bookmarkable and survive a refresh.
 */
export function useTabQuery<T extends string>(tabs: readonly T[], fallback: T) {
  const route = useRoute()
  const router = useRouter()

  const current = computed<T>(() => {
    const value = route.query.tab
    if (typeof value === 'string' && (tabs as readonly string[]).includes(value)) {
      return value as T
    }
    return fallback
  })

  function setTab(tab: string) {
    if (!(tabs as readonly string[]).includes(tab)) return
    const query = { ...route.query, tab }
    router.replace({ query })
  }

  return { current, setTab }
}
