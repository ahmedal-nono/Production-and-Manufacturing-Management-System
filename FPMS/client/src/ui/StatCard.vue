<template>
  <div class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
    <div class="flex items-start justify-between gap-3">
      <p class="text-sm font-medium text-fg-muted">{{ label }}</p>
      <span
        v-if="icon"
        :class="['grid size-9 shrink-0 place-items-center rounded-control', iconTones[tone]]"
        aria-hidden="true"
      >
        <component :is="icon" class="size-[18px]" />
      </span>
    </div>

    <p class="tabular mt-2.5 text-2xl font-semibold tracking-tight text-fg">{{ value }}</p>

    <p v-if="hint" class="mt-1 text-xs text-fg-subtle">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
import type { Component } from 'vue'

type StatTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

withDefaults(
  defineProps<{
    label: string
    value: string | number
    hint?: string
    icon?: Component
    tone?: StatTone
  }>(),
  { tone: 'neutral' },
)

const iconTones: Record<StatTone, string> = {
  neutral: 'bg-surface-muted text-fg-muted',
  accent: 'bg-accent-soft text-accent',
  success: 'bg-success-soft text-success',
  warning: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
  info: 'bg-info-soft text-info',
}
</script>
