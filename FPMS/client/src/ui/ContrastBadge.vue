<template>
  <span
    class="inline-flex items-center gap-1.5 text-xs"
    :aria-label="t('administration.branding.colors.contrastLabel')"
  >
    <Badge :tone="tone">{{ label }}</Badge>
    <span class="tabular-nums text-fg-subtle">{{ ratio.toFixed(1) }}:1</span>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import Badge from './Badge.vue'

const props = defineProps<{ ratio: number }>()

const { t } = useI18n()

const tone = computed(() => {
  if (props.ratio >= 4.5) return 'success' as const
  if (props.ratio >= 3) return 'warning' as const
  return 'danger' as const
})

const label = computed(() => {
  if (props.ratio >= 4.5) return t('administration.branding.colors.contrast.excellent')
  if (props.ratio >= 3) return t('administration.branding.colors.contrast.good')
  return t('administration.branding.colors.contrast.poor')
})
</script>
