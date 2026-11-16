<template>
  <Teleport to="body">
    <Transition name="confirm">
      <div
        v-if="state"
        class="fixed inset-0 z-[130] flex items-end justify-center bg-slate-950/60 p-0 backdrop-blur-[2px] sm:items-center sm:p-4"
        role="presentation"
        @mousedown.self="cancel"
      >
        <div
          ref="panel"
          role="alertdialog"
          aria-modal="true"
          :aria-label="state.title"
          class="w-full rounded-t-2xl border border-line bg-surface p-5 shadow-pop sm:max-w-md sm:rounded-card"
        >
          <div class="flex items-start gap-3">
            <span
              :class="[
                'grid size-10 shrink-0 place-items-center rounded-full',
                state.tone === 'danger'
                  ? 'bg-danger-soft text-danger'
                  : 'bg-info-soft text-info',
              ]"
              aria-hidden="true"
            >
              <TriangleAlert v-if="state.tone === 'danger'" class="size-5" />
              <CircleHelp v-else class="size-5" />
            </span>

            <div class="min-w-0 flex-1">
              <h2 class="text-base font-semibold text-fg">{{ state.title }}</h2>
              <p v-if="state.message" class="mt-1 text-sm text-fg-muted">{{ state.message }}</p>
            </div>
          </div>

          <div class="mt-5 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <Button variant="secondary" @click="cancel">{{ state.cancelLabel }}</Button>
            <Button :variant="state.tone === 'danger' ? 'danger' : 'primary'" @click="accept">
              {{ state.confirmLabel }}
            </Button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { CircleHelp, TriangleAlert } from '@lucide/vue'
import Button from '@/ui/Button.vue'
import { settleConfirm, useConfirmState } from '@/composables/useConfirm'

const state = useConfirmState()
const panel = ref<HTMLElement | null>(null)

function accept() {
  settleConfirm(true)
}

function cancel() {
  settleConfirm(false)
}

function onKeydown(event: KeyboardEvent) {
  if (!state.value) return
  if (event.key === 'Escape') {
    event.stopPropagation()
    cancel()
  } else if (event.key === 'Enter') {
    accept()
  }
}

watch(state, async (open) => {
  if (open) {
    document.addEventListener('keydown', onKeydown, true)
    await nextTick()
    panel.value?.querySelector<HTMLElement>('button')?.focus()
  } else {
    document.removeEventListener('keydown', onKeydown, true)
  }
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown, true)
})
</script>

<style scoped>
.confirm-enter-active,
.confirm-leave-active {
  transition: opacity 150ms ease;
}

.confirm-enter-from,
.confirm-leave-to {
  opacity: 0;
}
</style>
