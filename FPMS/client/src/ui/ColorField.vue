<template>
  <div class="space-y-2">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <label :for="pickerId" class="text-sm font-medium text-fg">{{ label }}</label>
      <span v-if="error" class="text-xs font-medium text-danger">{{ error }}</span>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <label
        class="relative grid size-11 shrink-0 cursor-pointer place-items-center overflow-hidden rounded-control border border-line-strong shadow-xs transition-shadow focus-within:ring-2 focus-within:ring-accent/30"
        :style="{ backgroundColor: safeValue }"
      >
        <input
          :id="pickerId"
          type="color"
          :value="safeValue"
          class="absolute inset-0 size-full cursor-pointer opacity-0"
          :aria-label="t('administration.branding.colors.pickColor', { label })"
          @input="onPick"
        />
        <Pipette class="size-4 text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.6)]" aria-hidden="true" />
      </label>

      <div class="flex flex-wrap gap-1.5" role="group" :aria-label="t('administration.branding.colors.paletteLabel')">
        <button
          v-for="swatch in palette"
          :key="swatch"
          type="button"
          class="size-8 rounded-full border border-black/10 shadow-xs transition-transform hover:scale-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg"
          :class="isSelected(swatch) ? 'ring-2 ring-fg ring-offset-2 ring-offset-surface' : ''"
          :style="{ backgroundColor: swatch }"
          :aria-pressed="isSelected(swatch)"
          :aria-label="t('administration.branding.colors.useColor', { color: swatch.toUpperCase() })"
          :title="swatch.toUpperCase()"
          @click="choose(swatch)"
        />
      </div>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <div class="relative w-[140px]">
        <input
          :id="inputId"
          v-model="text"
          type="text"
          dir="ltr"
          lang="en"
          maxlength="7"
          spellcheck="false"
          autocomplete="off"
          :placeholder="'#RRGGBB'"
          :aria-label="t('administration.branding.colors.hexLabel')"
          :aria-invalid="showInvalid || undefined"
          :class="[
            'h-11 w-full rounded-control border bg-surface px-3 font-mono text-sm uppercase text-fg shadow-xs transition-colors',
            'focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none',
            showInvalid ? 'border-danger' : 'border-line-strong',
          ]"
          @input="onTextInput"
          @blur="commitText"
        />
      </div>
      <slot name="status" />
    </div>

    <p v-if="showInvalid" class="text-xs text-danger">
      {{ t('administration.branding.colors.invalidHex') }}
    </p>
    <p v-else-if="hint" class="text-xs text-fg-muted">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Pipette } from '@lucide/vue'

import { isHexColor, normalizeHex } from '@/branding'

const props = withDefaults(
  defineProps<{
    modelValue: string
    label: string
    palette: string[]
    hint?: string
    error?: string
  }>(),
  { hint: undefined, error: undefined },
)

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const { t } = useI18n()
const uid = useId()
const inputId = computed(() => `hex-${uid}`)
const pickerId = computed(() => `picker-${uid}`)

const text = ref(props.modelValue.toUpperCase())
const touched = ref(false)

const safeValue = computed(() => (isHexColor(props.modelValue) ? props.modelValue : '#000000'))
const normalized = computed(() => normalizeHex(text.value))
const showInvalid = computed(() => touched.value && normalized.value === null)

watch(
  () => props.modelValue,
  (value) => {
    if (normalizeHex(value) !== normalized.value) text.value = value.toUpperCase()
  },
)

function isSelected(swatch: string) {
  return normalizeHex(swatch) === normalizeHex(props.modelValue)
}

function emitColor(value: string) {
  const normalizedValue = normalizeHex(value)
  if (!normalizedValue) return
  text.value = normalizedValue.toUpperCase()
  emit('update:modelValue', normalizedValue)
}

function choose(swatch: string) {
  touched.value = false
  emitColor(swatch)
}

function onPick(event: Event) {
  emitColor((event.target as HTMLInputElement).value)
}

function onTextInput(event: Event) {
  text.value = (event.target as HTMLInputElement).value
  touched.value = true
  const value = normalizeHex(text.value)
  if (value) emit('update:modelValue', value)
}

function commitText() {
  touched.value = true
  const value = normalizeHex(text.value)
  if (value) {
    text.value = value.toUpperCase()
    emit('update:modelValue', value)
  }
}
</script>
