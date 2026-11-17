<template>
  <!-- Embedded mode: render module content inline (used by the tabbed pages). -->
  <div v-if="embedded" :class="modern ? '' : 'legacy-scope'">
    <h2 v-if="title" class="mb-3 text-base font-semibold text-fg">{{ title }}</h2>
    <slot />
    <slot name="footer" />
  </div>

  <Teleport v-else to="body">
    <Transition name="dialog" appear :duration="200">
      <div
        v-if="visible"
        class="fixed inset-0 z-[100] flex items-end justify-center bg-slate-950/60 p-0 backdrop-blur-[2px] sm:items-center sm:p-4"
        role="presentation"
        @mousedown.self="close"
      >
        <div
          ref="panel"
          tabindex="-1"
          role="dialog"
          aria-modal="true"
          :aria-label="title || 'Dialog'"
          :class="[
            'flex max-h-[92dvh] w-full flex-col overflow-hidden border border-line bg-surface shadow-pop',
            'rounded-t-2xl sm:rounded-card',
            sizeClasses[size],
          ]"
        >
          <header
            v-if="title || $slots.header"
            class="flex items-center justify-between gap-4 border-b border-line px-4 py-3 sm:px-5"
          >
            <slot name="header">
              <h2 class="text-base font-semibold text-fg">{{ title }}</h2>
            </slot>
            <IconButton label="Close dialog" size="sm" @click="close">
              <X class="size-4" aria-hidden="true" />
            </IconButton>
          </header>

          <div v-else class="flex justify-end px-3 pt-3">
            <IconButton label="Close dialog" size="sm" @click="close">
              <X class="size-4" aria-hidden="true" />
            </IconButton>
          </div>

          <div
            :class="[
              'min-h-0 flex-1 overflow-y-auto px-4 py-4 sm:px-5',
              modern ? '' : 'legacy-scope',
            ]"
          >
            <slot />
          </div>

          <footer v-if="$slots.footer" class="border-t border-line px-4 py-3 sm:px-5">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { X } from '@lucide/vue'
import IconButton from '@/ui/IconButton.vue'

const props = withDefaults(
  defineProps<{
    visible: boolean
    title?: string
    size?: 'sm' | 'md' | 'lg' | 'xl'
    /** Render the content inline instead of a dialog (tabbed module pages). */
    embedded?: boolean
    /** Skip the legacy normalisation layer (rebuilds style themselves). */
    modern?: boolean
  }>(),
  { title: '', size: 'lg', embedded: false, modern: false },
)

const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const panel = ref<HTMLElement | null>(null)
const sizeClasses = {
  sm: 'sm:max-w-md',
  md: 'sm:max-w-xl',
  lg: 'sm:max-w-4xl',
  xl: 'sm:max-w-6xl',
}

let previouslyFocused: HTMLElement | null = null
let previousOverflow = ''

function close() {
  emit('update:visible', false)
}

function onKeydown(event: KeyboardEvent) {
  if (!props.visible) return
  if (event.key === 'Escape') {
    event.stopPropagation()
    close()
    return
  }
  if (event.key !== 'Tab' || !panel.value) return

  const focusable = panel.value.querySelectorAll<HTMLElement>(
    'a[href], button:not([disabled]), textarea, input, select, [tabindex]:not([tabindex="-1"])',
  )
  if (!focusable.length) return

  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  if (!first || !last) return

  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

watch(
  () => props.visible,
  async (open) => {
    if (props.embedded) return
    if (open) {
      previouslyFocused = document.activeElement as HTMLElement | null
      previousOverflow = document.body.style.overflow
      document.body.style.overflow = 'hidden'
      document.addEventListener('keydown', onKeydown)
      await nextTick()
      const initial = panel.value?.querySelector<HTMLElement>(
        'input:not([type="hidden"]), select, textarea, button',
      )
      ;(initial ?? panel.value)?.focus()
    } else {
      document.removeEventListener('keydown', onKeydown)
      document.body.style.overflow = previousOverflow
      previouslyFocused?.focus?.()
      previouslyFocused = null
    }
  },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  if (props.visible) document.body.style.overflow = previousOverflow
})
</script>

<style scoped>
.dialog-enter-active,
.dialog-leave-active {
  transition: opacity 160ms ease;
}

/* Never let a closing overlay swallow clicks if `transitionend` is missed. */
.dialog-leave-active {
  pointer-events: none;
}

.dialog-enter-active > div,
.dialog-leave-active > div {
  transition:
    transform 200ms ease,
    opacity 160ms ease;
}

.dialog-enter-from,
.dialog-leave-to {
  opacity: 0;
}

.dialog-enter-from > div,
.dialog-leave-to > div {
  transform: translateY(10px) scale(0.985);
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .dialog-enter-active,
  .dialog-leave-active,
  .dialog-enter-active > div,
  .dialog-leave-active > div {
    transition: none;
  }
}
</style>
