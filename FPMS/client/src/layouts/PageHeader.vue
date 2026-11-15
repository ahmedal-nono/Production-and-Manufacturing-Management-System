<template>
  <div class="mb-5 flex flex-col gap-3 sm:mb-6 sm:flex-row sm:items-end sm:justify-between">
    <div class="min-w-0">
      <p v-if="eyebrow" class="text-xs font-semibold tracking-wider text-accent uppercase">
        {{ eyebrow }}
      </p>
      <h1 class="mt-1 text-xl font-semibold tracking-tight text-fg sm:text-2xl">{{ title }}</h1>
      <p v-if="description" class="mt-1 max-w-2xl text-sm text-fg-muted">{{ description }}</p>
    </div>

    <div v-if="$slots.actions" class="flex flex-wrap items-center gap-2">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ title: string; description?: string; eyebrow?: string }>(), {
  description: '',
  eyebrow: '',
})
</script>
