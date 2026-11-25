<template>
  <div class="flex min-w-0 items-center gap-3">
    <span :class="logoWrapClasses">
      <img :src="logoSrc" alt="" class="size-full object-contain" />
    </span>

    <div v-if="showName" class="min-w-0">
      <p :class="nameClasses">{{ name }}</p>
      <p v-if="showTagline" :class="taglineClasses">{{ taglineText }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { useBranding } from '@/composables/useBranding'
import fallbackLogo from '@/assets/FPMS.webp'

const props = withDefaults(
  defineProps<{
    tone?: 'rail' | 'surface'
    size?: 'md' | 'lg'
    showName?: boolean
    showTagline?: boolean
    /** Overrides `app.tagline` (sign-in uses its own brand line). */
    tagline?: string
  }>(),
  {
    tone: 'rail',
    size: 'md',
    showName: true,
    showTagline: false,
  },
)

const { t } = useI18n()
const { name, logoUrl } = useBranding()

const logoSrc = computed(() => logoUrl.value || fallbackLogo)

const logoWrapClasses = computed(() => [
  'grid shrink-0 place-items-center overflow-hidden rounded-lg p-1',
  props.size === 'lg' ? 'size-10' : 'size-9',
  props.tone === 'rail' ? 'bg-white/10' : 'bg-surface-muted',
])

const nameClasses = computed(() => [
  'truncate font-semibold',
  props.size === 'lg' ? 'text-lg leading-tight' : 'text-[15px] leading-tight',
  props.tone === 'rail' ? 'text-white' : 'text-fg',
])

const taglineClasses = computed(() => [
  'truncate text-xs',
  props.tone === 'rail' ? 'text-rail-muted' : 'text-fg-subtle',
])

const taglineText = computed(() => props.tagline || t('app.tagline'))
</script>
