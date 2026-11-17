<template>
  <div>
    <Popup modern
      :embedded="embedded"
      :visible="showJobCardsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showJobCardsPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div class="relative w-full lg:max-w-sm">
          <label for="job-card-search" class="sr-only">Search job cards</label>
          <Search
            class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="job-card-search"
            v-model="filters.search"
            type="search"
            placeholder="Search by task, work order or center"
            :class="searchControlClasses"
          />
        </div>

        <div class="flex items-center gap-2 pb-1 text-xs text-fg-subtle lg:pb-3">
          <span class="size-1.5 rounded-full bg-success" aria-hidden="true" />
          <span>Synced {{ lastSynced }}</span>
        </div>
      </div>

      <div class="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-5">
        <Field label="Status" html-for="job-card-status-filter">
          <select id="job-card-status-filter" v-model="filters.status" :class="controlClasses">
            <option value="">All Statuses</option>
            <option v-for="status in statusOptions" :key="status" :value="status">
              {{ status }}
            </option>
          </select>
        </Field>

        <Field label="Priority" html-for="job-card-priority-filter">
          <select id="job-card-priority-filter" v-model="filters.priority" :class="controlClasses">
            <option value="">All Priorities</option>
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
          </select>
        </Field>

        <Field class="col-span-2 lg:col-span-1" label="Production line" html-for="job-card-line-filter">
          <select id="job-card-line-filter" v-model="filters.line" :class="controlClasses">
            <option value="">All Production Lines</option>
            <option v-for="line in productionLines" :key="line.id" :value="String(line.id)">
              {{ line.line_name }}
            </option>
          </select>
        </Field>

        <Field label="Due from" html-for="job-card-from-filter">
          <input id="job-card-from-filter" v-model="filters.fromDate" type="date" :class="controlClasses" />
        </Field>

        <Field label="Due to" html-for="job-card-to-filter">
          <input id="job-card-to-filter" v-model="filters.toDate" type="date" :class="controlClasses" />
        </Field>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="jobCardsLoading">Loading job cards…</template>
          <template v-else>
            Showing {{ filteredJobCards.length }} of {{ jobCards.length }}
            {{ jobCards.length === 1 ? 'job card' : 'job cards' }}
          </template>
        </p>

        <div class="flex items-center gap-1">
          <Button
            v-if="hasActiveFilters"
            variant="ghost"
            size="sm"
            @click="clearFilters"
          >
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            Clear filters
          </Button>
          <Button
            variant="ghost"
            size="sm"
            :loading="jobCardsLoading"
            @click="fetchJobCards"
          >
            <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
            Refresh
          </Button>
        </div>
      </div>

      <div
        v-if="listError"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        role="alert"
      >
        <p class="flex items-center gap-2">
          <AlertCircle class="size-4 shrink-0" aria-hidden="true" />
          {{ listError }}
        </p>
        <Button variant="secondary" size="sm" @click="fetchJobCards">Retry</Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">Job card</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Task</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Work order</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Assigned to</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                Line
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Priority</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
              <th scope="col" class="px-1 py-2.5 text-right font-semibold xl:px-3">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="jobCardsLoading" :rows="5" :cols="5" />
            <tr v-else-if="filteredJobCards.length === 0">
              <td colspan="8">
                <EmptyState
                  :icon="ListChecks"
                  :title="hasActiveFilters ? 'No matching job cards' : 'No job cards yet'"
                  :description="
                    hasActiveFilters
                      ? 'Try a different search term or clear the filters.'
                      : 'Job cards are generated automatically when a work order is created.'
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    Clear filters
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="card in filteredJobCards"
                :key="card.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3 font-mono text-xs whitespace-nowrap text-fg-muted">
                  JC-{{ card.id }}
                </td>
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">{{ card.task_name }}</p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle xl:hidden">
                    {{ card.work_order?.name }} · {{ getAssignedCenterName(card.assigned_to) }}
                  </p>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ card.work_order?.name ?? '—' }}
                </td>
                <td class="hidden px-3 py-3 text-fg-muted xl:table-cell">
                  {{ getAssignedCenterName(card.assigned_to) }}
                </td>
                <td
                  class="hidden px-3 py-3 whitespace-nowrap text-fg-muted min-[1440px]:table-cell"
                >
                  {{ getProductionLineName(card.work_order?.production_line) }}
                </td>
                <td class="px-3 py-3">
                  <Badge v-if="card.work_order?.priority" :tone="priorityTone(card.work_order.priority)">
                    {{ card.work_order.priority }}
                  </Badge>
                  <span v-else class="text-fg-subtle">—</span>
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(card.status)" dot>{{ card.status }}</Badge>
                </td>
                <td class="px-1 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton label="View job card" size="sm" @click="viewJobCardDetails(card)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton label="Update status" size="sm" @click="openStatusDialog(card)">
                      <RefreshCw class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- Mobile cards -->
      <div class="mt-3 md:hidden">
        <div v-if="jobCardsLoading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
          >
            <div class="h-4 w-1/2 rounded bg-surface-muted" />
            <div class="mt-2 h-3 w-1/3 rounded bg-surface-muted" />
            <div class="mt-4 h-3 w-2/3 rounded bg-surface-muted" />
          </div>
        </div>

        <EmptyState
          v-else-if="filteredJobCards.length === 0"
          :icon="ListChecks"
          :title="hasActiveFilters ? 'No matching job cards' : 'No job cards yet'"
          :description="
            hasActiveFilters
              ? 'Try a different search term or clear the filters.'
              : 'Job cards are generated automatically when a work order is created.'
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            Clear filters
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="card in filteredJobCards"
            :key="card.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">{{ card.task_name }}</p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">JC-{{ card.id }}</p>
              </div>
              <Badge :tone="statusTone(card.status)" dot>{{ card.status }}</Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">Work order</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">{{ card.work_order?.name ?? '—' }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Assigned to</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getAssignedCenterName(card.assigned_to) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Priority</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ card.work_order?.priority ?? '—' }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Due date</dt>
                <dd class="mt-0.5 font-medium text-fg">
                  {{ formatDate(card.work_order?.due_date) }}
                </dd>
              </div>
            </dl>

            <div class="mt-3 grid grid-cols-2 gap-2">
              <Button variant="secondary" size="sm" @click="viewJobCardDetails(card)">
                <template #icon><Eye class="size-4" aria-hidden="true" /></template>
                Details
              </Button>
              <Button size="sm" @click="openStatusDialog(card)">
                <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
                Update status
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <JobCardDetailsModal
      v-if="selectedJobCard"
      :job-card="selectedJobCard"
      :visible="showDetailsModal"
      :assigned-name="getAssignedCenterName(selectedJobCard.assigned_to)"
      :line-name="getProductionLineName(selectedJobCard.work_order?.production_line)"
      @close="showDetailsModal = false"
    />

    <UpdateStatusModal
      v-if="statusUpdateCard"
      :job-card="statusUpdateCard"
      :visible="showStatusModal"
      @close="showStatusModal = false"
      @status-updated="handleStatusUpdate"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { AlertCircle, Eye, ListChecks, RefreshCw, Search, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import JobCardDetailsModal from './JobCardDetailsModal.vue'
import UpdateStatusModal from './UpdateStatusModal.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { baseApiUrl } from '@/api'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

const API_BASE_URL = baseApiUrl
const JOB_CARDS_ENDPOINT = `${API_BASE_URL}/job_cards/`
const PRODUCTION_LINES_ENDPOINT = `${API_BASE_URL}/production-lines/`
const WORK_CENTERS_ENDPOINT = `${API_BASE_URL}/workcentre/workcenters/`

interface JobCardWorkOrder {
  id: number
  name: string
  quantity_required?: number
  due_date?: string | null
  priority?: string
  work_instruction?: number
  production_line?: number | null
  production_order?: number | null
}

interface JobCardRow {
  id: number
  task_name: string
  required_tools?: string
  required_materials?: string
  status: string
  assigned_to: number | null
  work_order: JobCardWorkOrder
}

interface ProductionLineRow {
  id: number
  line_name: string
}

interface WorkCenterRow {
  id: number
  name: string
}

defineProps<{
  showJobCardsPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits(['update:showJobCardsPopup'])

const jobCards = ref<JobCardRow[]>([])
const jobCardsLoading = ref(false)
const listError = ref('')
const productionLines = ref<ProductionLineRow[]>([])
const workCenters = ref<WorkCenterRow[]>([])
const lastSynced = ref<string>('just now')
const selectedJobCard = ref<JobCardRow | null>(null)
const statusUpdateCard = ref<JobCardRow | null>(null)

const showDetailsModal = ref(false)
const showStatusModal = ref(false)

const filters = ref({
  search: '',
  status: '',
  priority: '',
  line: '',
  fromDate: '',
  toDate: '',
})

const statusOptions = ['Not Started', 'In Progress', 'Completed']

const hasActiveFilters = computed(
  () =>
    filters.value.search.trim() !== '' ||
    filters.value.status !== '' ||
    filters.value.priority !== '' ||
    filters.value.line !== '' ||
    filters.value.fromDate !== '' ||
    filters.value.toDate !== '',
)

const fetchJobCards = async () => {
  listError.value = ''
  jobCardsLoading.value = true
  try {
    const { data } = await axios.get(JOB_CARDS_ENDPOINT)
    jobCards.value = Array.isArray(data) ? data : []
    lastSynced.value = new Intl.DateTimeFormat(undefined, { timeStyle: 'short' }).format(new Date())
  } catch (error) {
    console.error('Error fetching job cards:', error)
    listError.value = 'Failed to load job cards'
  } finally {
    jobCardsLoading.value = false
  }
}

const fetchProductionLines = async () => {
  try {
    const { data } = await axios.get(PRODUCTION_LINES_ENDPOINT)
    productionLines.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching production lines:', error)
  }
}

const fetchWorkCenters = async () => {
  try {
    const { data } = await axios.get(WORK_CENTERS_ENDPOINT)
    workCenters.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching work centers:', error)
  }
}

const dayStamp = (value?: string | null) => {
  if (!value) return null
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate(),
  ).padStart(2, '0')}`
}

const filteredJobCards = computed(() =>
  jobCards.value.filter((card) => {
    const q = filters.value.search.trim().toLowerCase()
    const matchSearch =
      q === '' ||
      card.task_name.toLowerCase().includes(q) ||
      (card.work_order?.name ?? '').toLowerCase().includes(q) ||
      String(card.id).includes(q) ||
      getAssignedCenterName(card.assigned_to).toLowerCase().includes(q)

    const matchStatus = filters.value.status === '' || card.status === filters.value.status
    const matchPriority =
      filters.value.priority === '' || card.work_order?.priority === filters.value.priority
    const matchLine =
      filters.value.line === '' ||
      String(card.work_order?.production_line ?? '') === filters.value.line

    const due = dayStamp(card.work_order?.due_date)
    const matchFrom = !filters.value.fromDate || (due !== null && due >= filters.value.fromDate)
    const matchTo = !filters.value.toDate || (due !== null && due <= filters.value.toDate)

    return matchSearch && matchStatus && matchPriority && matchLine && matchFrom && matchTo
  }),
)

const clearFilters = () => {
  filters.value = { search: '', status: '', priority: '', line: '', fromDate: '', toDate: '' }
}

const getAssignedCenterName = (centerId: number | null) => {
  if (!centerId) return 'Unassigned'
  const center = workCenters.value.find((c) => c.id === centerId)
  return center ? center.name : `Center #${centerId}`
}

const getProductionLineName = (lineId?: number | null) => {
  if (!lineId) return '—'
  const line = productionLines.value.find((l) => l.id === lineId)
  return line ? line.line_name : `Line #${lineId}`
}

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

const viewJobCardDetails = async (card: JobCardRow) => {
  selectedJobCard.value = card
  showDetailsModal.value = true
  try {
    const { data } = await axios.get(`${JOB_CARDS_ENDPOINT}${card.id}/`)
    selectedJobCard.value = data
  } catch (error) {
    console.error('Error fetching job card details:', error)
    toast.error('Could not load the latest job card details')
  }
}

const openStatusDialog = (card: JobCardRow) => {
  statusUpdateCard.value = card
  showStatusModal.value = true
}

const handleStatusUpdate = (updatedCard: JobCardRow) => {
  const index = jobCards.value.findIndex((c) => c.id === updatedCard.id)
  if (index !== -1 && jobCards.value[index]) {
    jobCards.value[index] = { ...jobCards.value[index], ...updatedCard }
  }
  const selected = selectedJobCard.value
  if (selected && selected.id === updatedCard.id) {
    selectedJobCard.value = { ...selected, ...updatedCard }
  }
  showStatusModal.value = false
}

onMounted(() => {
  fetchJobCards()
  fetchProductionLines()
  fetchWorkCenters()
})
</script>
