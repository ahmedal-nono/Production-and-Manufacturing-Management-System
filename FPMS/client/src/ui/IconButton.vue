<template>
  <button
    :type="type"
    :aria-label="label"
    :title="label"
    :class="classes"
    :disabled="disabled"
  >
    <slot />
  </button>
</template>

<script setup lang="ts">
import { computed } from 'vue'

type IconButtonVariant = 'ghost' | 'outline' | 'rail' | 'solid'
type IconButtonSize = 'sm' | 'md' | 'lg'

const props = withDefaults(
  defineProps<{
    /** Required: the button only renders an icon. */
    label: string
    variant?: IconButtonVariant
    size?: IconButtonSize
    type?: 'button' | 'submit' | 'reset'
    disabled?: boolean
  }>(),
  { variant: 'ghost', size: 'md', type: 'button' },
)

const sizes: Record<IconButtonSize, string> = {
  sm: 'size-9',
  md: 'size-11',
  lg: 'size-12',
}

const variants: Record<IconButtonVariant, string> = {
  ghost: 'text-fg-muted hover:bg-surface-muted hover:text-fg',
  outline: 'border border-line bg-surface text-fg-muted shadow-xs hover:bg-surface-hover hover:text-fg',
  rail: 'text-rail-muted hover:bg-rail-hover hover:text-rail-fg',
  solid: 'bg-accent text-accent-fg hover:bg-accent-hover',
}

const classes = computed(() => [
  'relative inline-flex shrink-0 cursor-pointer items-center justify-center rounded-control transition-colors duration-150 disabled:pointer-events-none disabled:opacity-55',
  sizes[props.size],
  variants[props.variant],
])
</script>
