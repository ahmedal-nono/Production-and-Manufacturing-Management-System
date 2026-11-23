<template>
  <div
    class="inline-flex shrink-0 items-center rounded-control border border-line bg-surface p-0.5"
    role="group"
    :aria-label="t('language.label')"
  >
    <button
      v-for="item in options"
      :key="item.value"
      type="button"
      :aria-pressed="locale === item.value"
      :aria-label="t('language.switchTo', { language: item.full })"
      :class="[
        'inline-flex h-8 min-w-9 cursor-pointer items-center justify-center rounded-[7px] px-2 text-xs font-semibold transition-colors',
        locale === item.value
          ? 'bg-accent-soft text-accent'
          : 'text-fg-muted hover:bg-surface-hover hover:text-fg',
      ]"
      @click="setLocale(item.value)"
    >
      {{ item.short }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useLocale } from '@/composables/useLocale'

const { t } = useI18n()
const { locale, setLocale } = useLocale()

const options = computed(() => [
  { value: 'ar' as const, short: 'ع', full: t('language.arabic') },
  { value: 'en' as const, short: 'EN', full: t('language.english') },
])
</script>
