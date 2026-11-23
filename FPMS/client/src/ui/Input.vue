<template>
  <div class="w-full">
    <label v-if="label" :for="fieldId" class="mb-1.5 block text-sm font-medium text-fg">
      {{ label }}
      <span v-if="required" class="text-danger" aria-hidden="true">*</span>
    </label>

    <div class="relative">
      <span
        v-if="$slots.prefix"
        class="pointer-events-none absolute inset-y-0 start-0 grid w-11 place-items-center text-fg-subtle"
      >
        <slot name="prefix" />
      </span>

      <input
        :id="fieldId"
        :dir="dir"
        :name="name"
        :type="type"
        :value="modelValue ?? ''"
        :placeholder="placeholder"
        :autocomplete="autocomplete"
        :inputmode="inputmode"
        :disabled="disabled"
        :readonly="readonly"
        :required="required"
        :minlength="minlength"
        :maxlength="maxlength"
        :aria-invalid="isInvalid || undefined"
        :aria-describedby="describedBy"
        :class="[
          'h-11 w-full rounded-control border bg-surface text-sm text-fg shadow-xs transition-colors',
          'placeholder:text-fg-subtle',
          'focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none',
          'disabled:cursor-not-allowed disabled:bg-surface-muted disabled:text-fg-subtle',
          'read-only:bg-surface-muted',
          $slots.prefix ? 'ps-11' : 'ps-3',
          $slots.suffix ? 'pe-11' : 'pe-3',
          isInvalid
            ? 'border-danger focus:border-danger focus:ring-danger/25'
            : 'border-line-strong hover:border-fg-subtle',
        ]"
        @input="onInput"
      />

      <span v-if="$slots.suffix" class="absolute inset-y-0 end-0 grid w-11 place-items-center">
        <slot name="suffix" />
      </span>
    </div>

    <p v-if="error" :id="errorId" class="mt-1.5 flex items-start gap-1 text-sm text-danger">
      <AlertCircle class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <span>{{ error }}</span>
    </p>
    <p v-else-if="hint" :id="hintId" class="mt-1.5 text-sm text-fg-muted">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, useId } from 'vue'
import { AlertCircle } from '@lucide/vue'

const props = withDefaults(
  defineProps<{
    modelValue?: string | number | null
    label?: string
    hint?: string
    error?: string
    id?: string
    name?: string
    type?: 'text' | 'email' | 'password' | 'search' | 'tel' | 'url' | 'number' | 'date'
    dir?: 'ltr' | 'rtl' | 'auto'
    placeholder?: string
    autocomplete?: string
    inputmode?: 'text' | 'email' | 'numeric' | 'tel' | 'url' | 'search'
    required?: boolean
    disabled?: boolean
    readonly?: boolean
    invalid?: boolean
    minlength?: number
    maxlength?: number
  }>(),
  { type: 'text' },
)

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const uid = useId()
const fieldId = computed(() => props.id || `input-${uid}`)
const errorId = computed(() => `${fieldId.value}-error`)
const hintId = computed(() => `${fieldId.value}-hint`)
const isInvalid = computed(() => props.invalid || Boolean(props.error))
const describedBy = computed(() => {
  if (props.error) return errorId.value
  if (props.hint) return hintId.value
  return undefined
})

function onInput(event: Event) {
  emit('update:modelValue', (event.target as HTMLInputElement).value)
}
</script>
