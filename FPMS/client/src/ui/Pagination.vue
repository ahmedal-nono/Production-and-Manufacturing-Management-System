<template>
  <nav
    v-if="total > 0"
    class="flex flex-col gap-3 border-t border-line px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
    :aria-label="t('common.pagination.label')"
  >
    <p class="tabular text-xs text-fg-subtle" aria-live="polite">
      {{ t('common.pagination.showing', {
        from: formatNumber(from),
        to: formatNumber(to),
        total: formatNumber(total),
      }) }}
    </p>

    <div class="flex flex-wrap items-center gap-3">
      <label class="flex items-center gap-2 text-xs text-fg-muted">
        <span class="whitespace-nowrap">{{ t('common.pagination.pageSize') }}</span>
        <select
          :value="pageSize"
          class="h-9 rounded-control border border-line-strong bg-surface px-2 text-sm text-fg focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none"
          @change="changePageSize"
        >
          <option v-for="size in pageSizes" :key="size" :value="size">{{ size }}</option>
        </select>
      </label>

      <div class="flex items-center gap-2">
        <Button
          variant="secondary"
          size="sm"
          :disabled="page <= 1"
          @click="emit('update:page', page - 1)"
        >
          {{ t('common.pagination.previous') }}
        </Button>
        <span class="tabular whitespace-nowrap text-xs text-fg-muted">
          {{ t('common.pagination.pageOf', { page: formatNumber(page), pages: formatNumber(totalPages) }) }}
        </span>
        <Button
          variant="secondary"
          size="sm"
          :disabled="page >= totalPages"
          @click="emit('update:page', page + 1)"
        >
          {{ t('common.pagination.next') }}
        </Button>
      </div>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import Button from '@/ui/Button.vue'
import { useFormatters } from '@/composables/useFormatters'

const props = withDefaults(
  defineProps<{
    page: number
    pageSize: number
    total: number
    pageSizes?: number[]
  }>(),
  { pageSizes: () => [25, 50, 100] },
)

const emit = defineEmits<{
  (event: 'update:page', value: number): void
  (event: 'update:pageSize', value: number): void
}>()

const { t } = useI18n()
const { number: formatNumber } = useFormatters()

const totalPages = computed(() =>
  Math.max(1, Math.ceil(props.total / props.pageSize)),
)
const from = computed(() =>
  props.total === 0 ? 0 : (props.page - 1) * props.pageSize + 1,
)
const to = computed(() => Math.min(props.page * props.pageSize, props.total))

const changePageSize = (event: Event) => {
  const value = Number((event.target as HTMLSelectElement).value)
  if (!Number.isNaN(value)) emit('update:pageSize', value)
}
</script>
