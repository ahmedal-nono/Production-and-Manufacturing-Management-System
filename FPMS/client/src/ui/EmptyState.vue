<template>
  <div class="flex flex-col items-center justify-center px-4 py-10 text-center">
    <span
      v-if="icon"
      class="grid size-12 place-items-center rounded-full bg-surface-muted text-fg-subtle"
      aria-hidden="true"
    >
      <component :is="icon" class="size-6" />
    </span>

    <p class="mt-3 text-sm font-semibold text-fg">{{ title }}</p>
    <p v-if="description" class="mt-1 max-w-sm text-sm text-fg-muted">{{ description }}</p>

    <div v-if="$slots.default" class="mt-4 flex flex-wrap items-center justify-center gap-2">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    title: string
    description?: string
    icon?: Component
  }>(),
  { description: '' },
)
</script>
