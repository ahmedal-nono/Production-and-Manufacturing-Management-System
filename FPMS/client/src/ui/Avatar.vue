<template>
  <span
    :class="[
      'relative inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-rail-active font-semibold text-rail-fg select-none',
      sizes[size],
    ]"
    :title="name"
  >
    <img
      v-if="src"
      :src="src"
      :alt="name ? t('common.avatarOf', { name }) : t('common.userAvatar')"
      class="size-full object-cover"
      loading="lazy"
    />
    <span v-else aria-hidden="true">{{ initials }}</span>
    <span v-if="!src && name" class="sr-only">{{ name }}</span>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = withDefaults(
  defineProps<{
    name?: string
    src?: string | null
    size?: 'sm' | 'md' | 'lg' | 'xl'
  }>(),
  { size: 'md' },
)

const sizes = {
  sm: 'size-8 text-xs',
  md: 'size-10 text-sm',
  lg: 'size-12 text-base',
  xl: 'size-20 text-2xl',
}

const initials = computed(() => {
  const parts = (props.name ?? '')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
  if (!parts.length) return '?'
  const first = parts[0]?.[0] ?? ''
  const last = parts.length > 1 ? (parts[parts.length - 1]?.[0] ?? '') : ''
  return (first + last).toUpperCase()
})
</script>
