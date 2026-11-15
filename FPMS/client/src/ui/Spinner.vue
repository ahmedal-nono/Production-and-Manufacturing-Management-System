<template>
  <span class="inline-flex items-center gap-2" role="status">
    <Loader2 :class="['animate-spin text-accent', sizes[size]]" aria-hidden="true" />
    <span v-if="label" class="text-sm text-fg-muted">{{ label }}</span>
    <span v-else class="sr-only">Loading</span>
  </span>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ size?: 'sm' | 'md' | 'lg'; label?: string }>(), { size: 'md' })

const sizes = {
  sm: 'size-4',
  md: 'size-5',
  lg: 'size-7',
}
</script>
