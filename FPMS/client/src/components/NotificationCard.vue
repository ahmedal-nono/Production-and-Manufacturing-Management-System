<template>
  <div
    :class="[
      'rounded-control border p-3.5',
      localIsRead ? 'border-line bg-surface' : 'border-info/30 bg-info-soft',
    ]"
  >
    <div class="flex items-start justify-between gap-3">
      <p class="min-w-0 text-sm font-semibold break-words text-fg">{{ title }}</p>
      <p class="shrink-0 text-xs whitespace-nowrap text-fg-subtle">{{ time }}</p>
    </div>

    <p v-if="body" class="mt-1 text-sm break-words text-fg-muted">{{ body }}</p>

    <div v-if="!localIsRead" class="mt-3">
      <button
        type="button"
        class="inline-flex min-h-9 cursor-pointer items-center rounded-control bg-surface px-3 text-xs font-semibold text-info shadow-xs ring-1 ring-info/30 transition-colors hover:bg-surface-hover"
        @click.stop="markAsRead"
      >
        {{ t('notifications.markRead') }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { defineProps, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps<{
  isRead: boolean
  time: string
  title: string
  body: string
  id: string
}>()

const emit = defineEmits<{ 'mark-as-read': [id: string] }>()

// Local state lets the card update instantly while the API call settles.
const localIsRead = ref(props.isRead)

const markAsRead = () => {
  localIsRead.value = true
  emit('mark-as-read', props.id)
}
</script>
