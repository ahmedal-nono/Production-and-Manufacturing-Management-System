<template>
  <div
    :class="
      props.variant === 'underline'
        ? 'flex gap-1 overflow-x-auto border-b border-line'
        : 'inline-flex max-w-full gap-1 overflow-x-auto rounded-control bg-surface-muted p-1'
    "
    role="tablist"
  >
    <template v-for="item in items" :key="item.value ?? item.label">
      <RouterLink v-if="item.to" v-slot="{ href, navigate, isExactActive }" :to="item.to" custom>
        <a
          :href="href"
          :class="tabClasses(isExactActive)"
          :aria-current="isExactActive ? 'page' : undefined"
          @click="navigate"
        >
          <component :is="item.icon" v-if="item.icon" class="size-4 shrink-0" aria-hidden="true" />
          <span class="whitespace-nowrap">{{ item.label }}</span>
        </a>
      </RouterLink>

      <button
        v-else
        type="button"
        role="tab"
        :aria-selected="item.value === modelValue"
        :class="tabClasses(item.value === modelValue)"
        @click="select(item.value)"
      >
        <component :is="item.icon" v-if="item.icon" class="size-4 shrink-0" aria-hidden="true" />
        <span class="whitespace-nowrap">{{ item.label }}</span>
      </button>
    </template>
  </div>
</template>

<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { TabItem } from './tabs'

const props = withDefaults(
  defineProps<{
    items: TabItem[]
    modelValue?: string
    variant?: 'underline' | 'pills'
  }>(),
  { variant: 'underline' },
)

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

function select(value?: string) {
  if (value !== undefined) emit('update:modelValue', value)
}

function tabClasses(active: boolean): string[] {
  const base =
    'inline-flex shrink-0 items-center gap-2 font-medium transition-colors focus-visible:outline-2'

  if (props.variant === 'pills') {
    return [
      base,
      'h-9 rounded-[8px] px-3 text-sm',
      active ? 'bg-surface text-fg shadow-xs' : 'text-fg-muted hover:text-fg',
    ]
  }

  return [
    base,
    'relative -mb-px h-11 border-b-2 px-3 text-sm',
    active
      ? 'border-accent text-fg'
      : 'border-transparent text-fg-muted hover:border-line-strong hover:text-fg',
  ]
}
</script>
