import { ref } from 'vue'

import { translate } from '@/i18n'

export interface ConfirmOptions {
  title: string
  message?: string
  confirmLabel?: string
  cancelLabel?: string
  tone?: 'default' | 'danger'
}

interface ConfirmState extends Required<Omit<ConfirmOptions, 'message'>> {
  message: string
}

const state = ref<ConfirmState | null>(null)
let resolver: ((value: boolean) => void) | null = null

export function useConfirmState() {
  return state
}

/**
 * Promise-based confirmation for destructive or irreversible actions.
 *
 * ```ts
 * if (await confirmAction({ title: 'Delete product?', tone: 'danger' })) { ... }
 * ```
 */
export function confirmAction(options: ConfirmOptions): Promise<boolean> {
  // A second request replaces the first: resolve the pending one as cancelled.
  resolver?.(false)

  state.value = {
    title: options.title,
    message: options.message ?? '',
    confirmLabel: options.confirmLabel ?? translate('actions.confirm'),
    cancelLabel: options.cancelLabel ?? translate('actions.cancel'),
    tone: options.tone ?? 'default',
  }

  return new Promise<boolean>((resolve) => {
    resolver = resolve
  })
}

export function settleConfirm(value: boolean) {
  const resolve = resolver
  resolver = null
  state.value = null
  resolve?.(value)
}
