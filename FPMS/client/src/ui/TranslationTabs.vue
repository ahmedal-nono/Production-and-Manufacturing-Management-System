<template>
  <div class="min-w-0">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <p class="text-sm font-medium text-fg">{{ label }}</p>
      <Badge v-if="flagged" tone="warning" class="px-1.5 py-0 text-[10px] leading-4">
        {{ t('common.translationMissing', { language: missingName }) }}
      </Badge>
    </div>

    <div class="mt-1.5 inline-flex gap-1 rounded-control bg-surface-muted p-1" role="tablist">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        type="button"
        role="tab"
        :aria-selected="active === tab.value"
        :class="[
          'inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-[8px] px-3 text-sm font-medium transition-colors',
          active === tab.value ? 'bg-surface text-fg shadow-xs' : 'text-fg-muted hover:text-fg',
        ]"
        @click="active = tab.value"
      >
        {{ tab.label }}
        <span
          v-if="tab.missing"
          class="size-1.5 rounded-full bg-warning"
          aria-hidden="true"
        />
      </button>
    </div>

    <label :for="activeId" class="sr-only">{{ activeLabel }}</label>
    <textarea
      :id="activeId"
      v-show="active === 'en'"
      :value="modelValue ?? ''"
      :dir="'ltr'"
      lang="en"
      :rows="rows"
      :placeholder="placeholder"
      :disabled="disabled"
      :class="[textareaClasses, 'mt-2']"
      @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
    />
    <textarea
      :id="`${activeId}-ar`"
      v-show="active === 'ar'"
      :value="ar ?? ''"
      dir="rtl"
      lang="ar"
      :rows="rows"
      :placeholder="placeholder"
      :disabled="disabled"
      :class="[textareaClasses, 'mt-2']"
      @input="emit('update:ar', ($event.target as HTMLTextAreaElement).value)"
    />

    <p v-if="error" class="mt-1.5 text-sm text-danger">{{ error }}</p>
    <p v-else-if="hint" class="mt-1.5 text-sm text-fg-muted">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { useI18n } from 'vue-i18n'
import Badge from './Badge.vue'
import { textareaClasses } from './field'
import { missingTranslation } from '@/i18n/helpers'

const props = withDefaults(
  defineProps<{
    modelValue?: string | null
    ar?: string | null
    label: string
    id?: string
    rows?: number
    placeholder?: string
    hint?: string
    error?: string
    disabled?: boolean
  }>(),
  { modelValue: '', ar: '', rows: 5 },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
  'update:ar': [value: string]
}>()

const { t } = useI18n()
const uid = useId()
const baseId = computed(() => props.id || `tt-${uid}`)
const activeId = computed(() => `${baseId.value}-${active.value}`)
const active = ref<'en' | 'ar'>('en')

const missing = computed(() => missingTranslation(props.modelValue, props.ar))
const flagged = computed(() => missing.value !== null)
const missingName = computed(() =>
  missing.value === 'ar' ? t('common.arabic') : t('common.english'),
)

const tabs = computed(() => [
  { value: 'en' as const, label: t('common.english'), missing: missing.value === 'en' },
  { value: 'ar' as const, label: t('common.arabic'), missing: missing.value === 'ar' },
])
const activeLabel = computed(
  () => `${props.label} — ${active.value === 'ar' ? t('common.arabic') : t('common.english')}`,
)
</script>
