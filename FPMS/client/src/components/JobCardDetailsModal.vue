<template>
  <Popup modern title="Job card details" size="lg" :visible="visible" @update:visible="emit('close')">
    <div class="rounded-card border border-line bg-surface-muted/60 p-4">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <p class="font-mono text-xs text-fg-subtle">JC-{{ jobCard.id }}</p>
          <p class="mt-0.5 truncate text-base font-semibold text-fg">{{ jobCard.task_name }}</p>
          <p class="mt-1 text-xs text-fg-muted">
            {{ jobCard.work_order?.name ?? 'No work order' }} · {{ lineName }}
          </p>
        </div>
        <Badge :tone="statusTone(jobCard.status)" dot>{{ jobCard.status }}</Badge>
      </div>
    </div>

    <dl class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Work order</dt>
        <dd class="mt-1 text-sm text-fg">{{ jobCard.work_order?.name ?? '—' }}</dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Assigned to</dt>
        <dd class="mt-1 text-sm text-fg">{{ assignedName }}</dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Priority</dt>
        <dd class="mt-1">
          <Badge v-if="jobCard.work_order?.priority" :tone="priorityTone(jobCard.work_order.priority)">
            {{ jobCard.work_order.priority }}
          </Badge>
          <span v-else class="text-sm text-fg-subtle">—</span>
        </dd>
      </div>
      <div>
        <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Due date</dt>
        <dd class="mt-1 text-sm text-fg">{{ formatDate(jobCard.work_order?.due_date) }}</dd>
      </div>
    </dl>

    <div class="mt-5 space-y-4 border-t border-line pt-4">
      <section>
        <h3 class="flex items-center gap-2 text-sm font-semibold text-fg">
          <Wrench class="size-4 text-fg-subtle" aria-hidden="true" />
          Required tools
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
        <p v-else class="mt-1 text-sm text-fg-subtle">None specified</p>
      </section>

      <section>
        <h3 class="flex items-center gap-2 text-sm font-semibold text-fg">
          <Package class="size-4 text-fg-subtle" aria-hidden="true" />
          Required materials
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
        <p v-else class="mt-1 text-sm text-fg-subtle">None specified</p>
      </section>
    </div>

    <template #footer>
      <div class="flex justify-end">
        <Button variant="secondary" @click="emit('close')">Close</Button>
      </div>
    </template>
  </Popup>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Package, Wrench } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Badge from '@/ui/Badge.vue'
import Button from '@/ui/Button.vue'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface JobCardDetails {
  id: number
  task_name: string
  status: string
  required_tools?: string
  required_materials?: string
  work_order?: {
    name?: string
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
  { assignedName: 'Unassigned', lineName: '—' },
)

const emit = defineEmits(['close'])

const splitList = (value?: string) =>
  (value ?? '')
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean)

const tools = computed(() => splitList(props.jobCard.required_tools))
const materials = computed(() => splitList(props.jobCard.required_materials))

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

const dateFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

const formatDate = (value?: string | null) => {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value).split('T')[0] ?? '—'
  return dateFormatter.format(date)
}
</script>
