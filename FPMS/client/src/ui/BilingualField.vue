<template>
  <fieldset class="min-w-0 border-0 p-0">
    <legend class="flex flex-wrap items-center gap-2 text-sm font-medium text-fg">
      <span>{{ label }}</span>
      <Badge v-if="flagged" tone="warning" class="px-1.5 py-0 text-[10px] leading-4">
        {{ t('common.translationMissing', { language: missingName }) }}
      </Badge>
    </legend>

    <div class="mt-1.5 grid gap-3 sm:grid-cols-2">
      <div class="min-w-0">
        <label :for="enId" class="mb-1 block text-xs font-medium text-fg-subtle">
          {{ t('common.english') }}
          <span v-if="required" class="text-danger" aria-hidden="true">*</span>
        </label>
        <Input
          :id="enId"
          :model-value="modelValue"
          :type="type"
          dir="ltr"
          lang="en"
          :placeholder="placeholder"
          :disabled="disabled"
          :maxlength="maxlength"
          :required="required"
          :invalid="Boolean(error)"
          @update:model-value="emit('update:modelValue', $event)"
        />
      </div>

      <div class="min-w-0">
        <label :for="arId" class="mb-1 block text-xs font-medium text-fg-subtle">
          {{ t('common.arabic') }}
        </label>
        <Input
          :id="arId"
          :model-value="ar"
          :type="type"
          dir="rtl"
          lang="ar"
          :placeholder="placeholder"
          :disabled="disabled"
          :maxlength="maxlength"
          @update:model-value="emit('update:ar', $event)"
        />
      </div>
    </div>

    <p v-if="error" class="mt-1.5 text-sm text-danger">{{ error }}</p>
    <p v-else-if="hint" class="mt-1.5 text-sm text-fg-muted">{{ hint }}</p>
  </fieldset>
</template>

<script setup lang="ts">
import { computed, useId } from 'vue'
import { useI18n } from 'vue-i18n'
import Badge from './Badge.vue'
import Input from './Input.vue'
import { missingTranslation } from '@/i18n/helpers'

const props = withDefaults(
  defineProps<{
    /** English value (the legacy, required column). */
    modelValue?: string | null
    /** Arabic value (`_ar` column). */
    ar?: string | null
    label: string
    id?: string
    type?: 'text' | 'email' | 'url' | 'tel'
    placeholder?: string
    hint?: string
    error?: string
    disabled?: boolean
    required?: boolean
    maxlength?: number
    /** Hide the “translation missing” badge (e.g. inside a dense inline form). */
    quiet?: boolean
  }>(),
  {
    modelValue: '',
    ar: '',
    type: 'text',
    maxlength: undefined,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
  'update:ar': [value: string]
}>()

const { t } = useI18n()
const uid = useId()
const enId = computed(() => (props.id ? `${props.id}-en` : `bi-${uid}-en`))
const arId = computed(() => (props.id ? `${props.id}-ar` : `bi-${uid}-ar`))
const missing = computed(() => missingTranslation(props.modelValue, props.ar))
const flagged = computed(() => (props.quiet ? null : missing.value))
const missingName = computed(() =>
  missing.value === 'ar' ? t('common.arabic') : t('common.english'),
)
</script>
