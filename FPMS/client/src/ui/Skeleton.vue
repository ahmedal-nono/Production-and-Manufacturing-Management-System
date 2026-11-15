<template>
  <div v-if="variant === 'text'" class="space-y-2" aria-hidden="true">
    <div
      v-for="line in rows"
      :key="line"
      class="h-3 animate-pulse rounded bg-surface-muted"
      :class="line === rows ? 'w-3/5' : 'w-full'"
    />
  </div>

  <div
    v-else-if="variant === 'table'"
    class="space-y-2 py-2"
    aria-hidden="true"
  >
    <div class="h-9 animate-pulse rounded bg-surface-muted" />
    <div v-for="line in rows" :key="line" class="h-12 animate-pulse rounded bg-surface-muted/70" />
  </div>

  <div
    v-else-if="variant === 'card'"
    class="h-28 animate-pulse rounded-card border border-line bg-surface-muted/60"
    aria-hidden="true"
  />

  <div
    v-else
    class="animate-pulse rounded-control bg-surface-muted"
    :class="blockClass"
    aria-hidden="true"
  />
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    variant?: 'text' | 'block' | 'card' | 'table'
    rows?: number
    height?: string
  }>(),
  { variant: 'text', rows: 3 },
)

const blockClass = computed(() => props.height ?? 'h-10 w-full')
</script>
