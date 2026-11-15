<template>
  <section class="rounded-card border border-line bg-surface shadow-card">
    <header
      v-if="title || $slots.header || $slots.actions"
      class="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3.5 sm:px-5"
    >
      <slot name="header">
        <div class="min-w-0">
          <h2 class="truncate text-[15px] font-semibold text-fg">{{ title }}</h2>
          <p v-if="subtitle" class="mt-0.5 text-sm text-fg-muted">{{ subtitle }}</p>
        </div>
      </slot>

      <div v-if="$slots.actions" class="flex shrink-0 flex-wrap items-center gap-2">
        <slot name="actions" />
      </div>
    </header>

    <div :class="bodyClasses">
      <slot />
    </div>

    <footer v-if="$slots.footer" class="border-t border-line px-4 py-3 sm:px-5">
      <slot name="footer" />
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    title?: string
    subtitle?: string
    padding?: 'none' | 'sm' | 'md'
  }>(),
  { padding: 'md' },
)

const bodyClasses = computed(() => {
  if (props.padding === 'none') return ''
  if (props.padding === 'sm') return 'p-3 sm:p-4'
  return 'p-4 sm:p-5'
})
</script>
