import { readonly, ref } from 'vue'

export type ToastTone = 'success' | 'error' | 'info'

export interface ToastItem {
  id: number
  message: string
  tone: ToastTone
  /** Optional longer explanation, rendered under the message. */
  detail?: string
}

/* Module-level state: every caller shares the same queue. */
const items = ref<ToastItem[]>([])
let nextId = 1
const timers = new Map<number, ReturnType<typeof setTimeout>>()

function dismiss(id: number) {
  const timer = timers.get(id)
  if (timer) {
    clearTimeout(timer)
    timers.delete(id)
  }
  items.value = items.value.filter((item) => item.id !== id)
}

function push(tone: ToastTone, message: string, detail?: string, timeout = 4000) {
  const id = nextId++
  items.value = [...items.value, { id, tone, message, detail }]
  if (timeout > 0) {
    timers.set(
      id,
      setTimeout(() => dismiss(id), timeout),
    )
  }
  return id
}

/**
 * Tiny toast queue so modules can report success/failure without an alert().
 * Usage: `toast.success('Product saved')`.
 */
export const toast = {
  success: (message: string, detail?: string) => push('success', message, detail),
  error: (message: string, detail?: string) => push('error', message, detail, 6000),
  info: (message: string, detail?: string) => push('info', message, detail),
  dismiss,
}

export function useToast() {
  return { items: readonly(items), dismiss, push }
}
