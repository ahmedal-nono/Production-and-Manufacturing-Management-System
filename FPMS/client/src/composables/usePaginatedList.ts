import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import axios from 'axios'

export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

interface Options {
  pageSize?: number
  debounceMs?: number
}

/**
 * Server-side list state for the inventory tables.
 *
 * The API paginates only when `page`/`page_size` are sent, so this composable
 * always opts in and normalises the `{count, next, previous, results}` envelope.
 * Filter getters are watched with a short debounce, stale requests are aborted,
 * and changing a filter always returns to the first page.
 */
export function usePaginatedList<T>(
  url: string,
  filters: () => Record<string, unknown>,
  options: Options = {},
) {
  const items = ref([]) as Ref<T[]>
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(options.pageSize ?? 25)
  const loading = ref(false)
  const failed = ref(false)
  const debounceMs = options.debounceMs ?? 300

  let controller: AbortController | null = null
  let debounceTimer: ReturnType<typeof setTimeout> | null = null
  let requestId = 0

  const totalPages = computed(() =>
    Math.max(1, Math.ceil(total.value / pageSize.value)),
  )
  const from = computed(() =>
    total.value === 0 ? 0 : (page.value - 1) * pageSize.value + 1,
  )
  const to = computed(() => Math.min(page.value * pageSize.value, total.value))

  const queryParams = computed(() => {
    const cleaned: Record<string, unknown> = {}
    for (const [key, value] of Object.entries(filters())) {
      if (value === '' || value === null || value === undefined) continue
      cleaned[key] = value
    }
    return cleaned
  })

  const load = async () => {
    controller?.abort()
    controller = new AbortController()
    const id = ++requestId
    loading.value = true
    failed.value = false
    try {
      const { data } = await axios.get<PaginatedResponse<T>>(url, {
        params: {
          ...queryParams.value,
          page: page.value,
          page_size: pageSize.value,
        },
        signal: controller.signal,
      })
      if (id !== requestId) return
      items.value = Array.isArray(data?.results) ? data.results : []
      total.value = Number(data?.count ?? 0)
      if (page.value > totalPages.value) {
        page.value = totalPages.value
        void load()
      }
    } catch (error) {
      if (axios.isCancel(error) || id !== requestId) return
      items.value = []
      total.value = 0
      failed.value = true
    } finally {
      if (id === requestId) loading.value = false
    }
  }

  const reload = async () => {
    page.value = 1
    await load()
  }

  const setPage = (value: number) => {
    const next = Math.min(Math.max(1, Math.trunc(value)), totalPages.value)
    if (next === page.value) return
    page.value = next
    void load()
  }

  const setPageSize = (value: number) => {
    const next = Math.max(1, Math.trunc(value))
    if (next === pageSize.value) return
    pageSize.value = next
    page.value = 1
    void load()
  }

  const clearDebounce = () => {
    if (debounceTimer) {
      clearTimeout(debounceTimer)
      debounceTimer = null
    }
  }

  watch(
    queryParams,
    () => {
      clearDebounce()
      debounceTimer = setTimeout(() => {
        page.value = 1
        void load()
      }, debounceMs)
    },
    { deep: true },
  )

  onBeforeUnmount(() => {
    clearDebounce()
    controller?.abort()
  })

  return {
    items,
    total,
    page,
    pageSize,
    totalPages,
    from,
    to,
    loading,
    failed,
    load,
    reload,
    setPage,
    setPageSize,
  }
}
