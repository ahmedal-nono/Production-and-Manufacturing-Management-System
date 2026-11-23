<template>
  <Popup :title="t('jobCards.detailsTitle')" size="lg" :visible="visible" @update:visible="emit('close')">
    <div class="rounded-card border border-line bg-surface-muted/60 p-4">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <p class="font-mono text-xs text-fg-subtle">JC-{{ jobCard.id }}</p>
          <p class="mt-0.5 truncate text-base font-semibold text-fg">
            <LocalizedText :en="jobCard.task_name" :ar="jobCard.task_name_ar" />
          </p>
          <p class="mt-1 flex min-w-0 flex-wrap items-center gap-1 text-xs text-fg-muted">
            <LocalizedText
              v-if="jobCard.work_order?.name || jobCard.work_order?.name_ar"
              :en="jobCard.work_order?.name"
              :ar="jobCard.work_order?.name_ar"
              ::show-missing="false"
            />
            <template v-else>{{ t('jobCards.noWorkOrder') }}</template>
            <span aria-hidden="true">·</span>
            <span class="truncate">{{ lineName || '—' }}</span>
          </p>
        </div>
        <Badge :tone="statusTone(jobCard.status)" dot>
          {{ enumLabel('jobCardStatus', jobCard.status) }}
        </Badge>
      </div>
    </div>

    <dl class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
          {{ t('jobCards.fields.workOrder') }}
        </dt>
        <dd class="mt-1 text-sm text-fg">
          <LocalizedText
            v-if="jobCard.work_order?.name || jobCard.work_order?.name_ar"
            :en="jobCard.work_order?.name"
            :ar="jobCard.work_order?.name_ar"
            ::show-missing="false"
          />
          <template v-else>—</template>
        </dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
          {{ t('jobCards.fields.assignedTo') }}
        </dt>
        <dd class="mt-1 text-sm text-fg">{{ assignedName || t('jobCards.unassigned') }}</dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
          {{ t('jobCards.fields.priority') }}
        </dt>
        <dd class="mt-1">
          <Badge v-if="jobCard.work_order?.priority" :tone="priorityTone(jobCard.work_order.priority)">
            {{ enumLabel('priority', jobCard.work_order.priority) }}
          </Badge>
          <span v-else class="text-sm text-fg-subtle">—</span>
        </dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
          {{ t('jobCards.fields.dueDate') }}
        </dt>
        <dd class="mt-1 text-sm text-fg">{{ formatDate(jobCard.work_order?.due_date) }}</dd>
      </div>
    </dl>

    <div class="mt-5 space-y-4 border-t border-line pt-4">
      <section>
        <h3 class="flex items-center gap-2 text-sm font-semibold text-fg">
          <Wrench class="size-4 text-fg-subtle" aria-hidden="true" />
          {{ t('jobCards.requiredTools') }}
        </h3>
        <ul v-if="tools.length" class="mt-2 flex flex-wrap gap-2">
          <li
            v-for="tool in tools"
            :key="tool"
            class="rounded-full border border-line bg-surface-muted px-2.5 py-1 text-xs font-medium text-fg-muted"
          >
            {{ tool }}
          </li>
        </ul>
        <p v-else class="mt-1 text-sm text-fg-subtle">{{ t('jobCards.noneSpecified') }}</p>
      </section>

      <section>
        <h3 class="flex items-center gap-2 text-sm font-semibold text-fg">
          <Package class="size-4 text-fg-subtle" aria-hidden="true" />
          {{ t('jobCards.requiredMaterials') }}
        </h3>
        <ul v-if="materials.length" class="mt-2 flex flex-wrap gap-2">
          <li
            v-for="material in materials"
            :key="material"
            class="rounded-full border border-line bg-surface-muted px-2.5 py-1 text-xs font-medium text-fg-muted"
          >
            {{ material }}
          </li>
        </ul>
        <p v-else class="mt-1 text-sm text-fg-subtle">{{ t('jobCards.noneSpecified') }}</p>
      </section>
    </div>

    <template #footer>
      <div class="flex justify-end">
        <Button variant="secondary" @click="emit('close')">{{ t('jobCards.close') }}</Button>
      </div>
    </template>
  </Popup>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Package, Wrench } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Badge from '@/ui/Badge.vue'
import Button from '@/ui/Button.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { date: formatDate } = useFormatters()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface JobCardDetails {
  id: number
  task_name: string
  task_name_ar?: string
  status: string
  required_tools?: string
  required_tools_ar?: string
  required_materials?: string
  required_materials_ar?: string
  work_order?: {
    name?: string
    name_ar?: string
    priority?: string
    due_date?: string | null
    production_line?: number | null
  } | null
}

const props = withDefaults(
  defineProps<{
    jobCard: JobCardDetails
    visible: boolean
    assignedName?: string
    lineName?: string
  }>(),
  { assignedName: '', lineName: '—' },
)

const emit = defineEmits(['close'])

const splitList = (value?: string) =>
  (value ?? '')
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean)

const tools = computed(() =>
  splitList(pickLocalized(props.jobCard.required_tools, props.jobCard.required_tools_ar)),
)
const materials = computed(() =>
  splitList(pickLocalized(props.jobCard.required_materials, props.jobCard.required_materials_ar)),
)

const statusTone = (status: string): BadgeTone => {
  switch (status) {
    case 'Completed':
      return 'success'
    case 'In Progress':
      return 'info'
    case 'On Hold':
      return 'warning'
    case 'Cancelled':
      return 'danger'
    default:
      return 'neutral'
  }
}

const priorityTone = (priority: string): BadgeTone => {
  switch (priority) {
    case 'High':
      return 'danger'
    case 'Medium':
      return 'warning'
    case 'Low':
      return 'success'
    default:
      return 'neutral'
  }
}

</script>
