<template>
  <div :class="['space-y-1.5', inline ? 'flex items-center gap-3 space-y-0' : '']">
    <label v-if="label" :for="htmlFor" :class="labelClasses">
      {{ label }}
      <span v-if="required" class="text-danger" aria-hidden="true">*</span>
    </label>

    <slot :described-by="describedBy" :invalid="invalid" />

    <p v-if="error" :id="errorId" class="text-sm text-danger">{{ error }}</p>
    <p v-else-if="hint" :id="hintId" class="text-sm text-fg-muted">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, useId } from 'vue'

const props = withDefaults(
  defineProps<{
    label?: string
    htmlFor?: string
    hint?: string
    error?: string
    required?: boolean
    inline?: boolean
  }>(),
  { inline: false },
)

const uid = useId()
const controlId = computed(() => props.htmlFor || `control-${uid}`)
const errorId = computed(() => `${controlId.value}-error`)
const hintId = computed(() => `${controlId.value}-hint`)
const describedBy = computed(() => {
  if (props.error) return errorId.value
  if (props.hint) return hintId.value
  return undefined
})
const invalid = computed(() => Boolean(props.error))
const labelClasses = computed(() =>
  props.inline ? 'text-sm font-medium text-fg' : 'block text-sm font-medium text-fg',
)
</script>
