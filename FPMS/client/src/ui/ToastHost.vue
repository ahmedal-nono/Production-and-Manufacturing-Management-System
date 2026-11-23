<template>
  <Teleport to="body">
    <div
      class="pointer-events-none fixed inset-x-0 bottom-0 z-[120] flex flex-col items-center gap-2 p-3 sm:inset-x-auto sm:end-4 sm:bottom-4 sm:items-end sm:p-0"
      role="status"
      aria-live="polite"
    >
      <TransitionGroup name="toast">
        <div
          v-for="item in items"
          :key="item.id"
          :class="[
            'pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-card border px-3.5 py-3 shadow-raised',
            tones[item.tone],
          ]"
        >
          <component
            :is="icons[item.tone]"
            class="mt-0.5 size-5 shrink-0"
            aria-hidden="true"
          />
          <div class="min-w-0 flex-1">
            <p class="text-sm font-medium break-words">{{ item.message }}</p>
            <p v-if="item.detail" class="mt-0.5 text-xs break-words opacity-90">
              {{ item.detail }}
            </p>
          </div>
          <button
            type="button"
            class="-me-1 grid size-8 shrink-0 place-items-center rounded-control opacity-70 transition-opacity hover:opacity-100"
            :aria-label="t('actions.dismiss')"
            @click="dismiss(item.id)"
          >
            <X class="size-4" aria-hidden="true" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { CircleAlert, CircleCheck, Info, X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { useToast, type ToastTone } from '@/composables/useToast'

const { t } = useI18n()
const { items, dismiss } = useToast()

const tones: Record<ToastTone, string> = {
  success: 'border-success/30 bg-success-soft text-success',
  error: 'border-danger/30 bg-danger-soft text-danger',
  info: 'border-line bg-surface text-fg',
}

const icons = {
  success: CircleCheck,
  error: CircleAlert,
  info: Info,
}
</script>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 160ms ease,
    transform 160ms ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>

