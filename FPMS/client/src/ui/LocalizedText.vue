<template>
  <span :dir="direction" class="inline-flex max-w-full items-center gap-1.5">
    <span class="min-w-0">{{ text }}</span>
    <Badge
      v-if="flagged"
      tone="warning"
      class="shrink-0 px-1.5 py-0 text-[10px] leading-4"
      :title="t('common.translationMissingHint', { language: missingName })"
    >
      {{ flagged === 'ar' ? 'AR' : 'EN' }}
    </Badge>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import Badge from './Badge.vue'
import { currentLocale } from '@/i18n'
import { missingTranslation, pickLocalized } from '@/i18n/helpers'

const props = withDefaults(
  defineProps<{
    en?: string | null
    ar?: string | null
    /** Set false inside dense cells where the badge would crowd the text. */
    showMissing?: boolean
    /** Direction of the rendered value: `auto` is safest for mixed data. */
    dir?: 'auto' | 'ltr' | 'rtl'
  }>(),
  { showMissing: true, dir: 'auto' },
)

const { t, locale } = useI18n()

const text = computed(() => pickLocalized(props.en, props.ar, locale.value === 'ar' ? 'ar' : 'en'))
const missing = computed(() => missingTranslation(props.en, props.ar))
const flagged = computed(() => (props.showMissing ? missing.value : null))
const missingName = computed(() =>
  missing.value === 'ar' ? t('common.arabic') : t('common.english'),
)
const direction = computed(() => props.dir ?? (currentLocale() === 'ar' ? 'rtl' : 'ltr'))
</script>
