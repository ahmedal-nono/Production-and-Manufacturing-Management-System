<template>
  <Popup
    modern
    :embedded="embedded"
    :visible="showReworkPopup"
    @update:visible="(value: boolean) => emitEvent('update:showReworkPopup', value)"
  >
    <!-- Toolbar -->
    <div class="flex flex-col gap-3">
      <div class="relative w-full sm:max-w-sm">
        <label for="rework-search" class="sr-only">Search rework requests</label>
        <Search
          class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
          aria-hidden="true"
        />
        <input
          id="rework-search"
          v-model="searchQuery"
          type="search"
          placeholder="Search work order, product or component"
          :class="searchControlClasses"
        />
      </div>

      <div class="grid grid-cols-2 gap-3 sm:flex sm:flex-wrap sm:items-center">
        <div class="sm:w-40">
          <label for="rework-status" class="sr-only">Filter by status</label>
          <select id="rework-status" v-model="statusFilter" :class="controlClasses">
            <option value="All">All statuses</option>
            <option value="Open">Open</option>
            <option value="Completed">Completed</option>
          </select>
        </div>

        <div class="sm:w-48">
          <label for="rework-defect" class="sr-only">Filter by defect type</label>
          <select id="rework-defect" v-model="defectFilter" :class="controlClasses">
            <option value="All">All defect types</option>
            <option v-for="type in defectOptions" :key="type" :value="type">{{ type }}</option>
          </select>
        </div>

        <div class="col-span-2 sm:col-span-1 sm:w-44">
          <label for="rework-date" class="sr-only">Filter by last updated date</label>
          <input id="rework-date" v-model="dateFilter" type="date" :class="controlClasses" />
        </div>
      </div>
    </div>

    <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
      <p class="text-xs text-fg-subtle" aria-live="polite">
        <template v-if="reworksLoading">Loading rework requests…</template>
        <template v-else>
          Showing {{ filteredReworks.length }} of {{ reworks.length }}
          {{ reworks.length === 1 ? 'rework request' : 'rework requests' }}<template v-if="reworks.length"> · {{ openCount }} open · {{ completedCount }} completed</template>
        </template>
      </p>

      <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
        <template #icon><X class="size-4" aria-hidden="true" /></template>
        Clear filters
      </Button>
    </div>

    <div
      v-if="listError"
      role="alert"
      class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
    >
      <p class="flex items-start gap-2">
        <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span>{{ listError }}</span>
      </p>
      <Button variant="secondary" size="sm" @click="loadReworks">Retry</Button>
    </div>

    <!-- Desktop table -->
    <div class="mt-3 hidden overflow-x-auto rounded-card border border-line xl:block">
      <table class="w-full text-left text-sm">
        <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
          <tr>
            <th scope="col" class="px-3 py-2.5 font-semibold">Rework</th>
            <th scope="col" class="px-3 py-2.5 font-semibold">Work order</th>
            <th scope="col" class="px-3 py-2.5 font-semibold">Defect type</th>
            <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
              Component
            </th>
            <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
              Assigned to
            </th>
            <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Updated</th>
            <th v-if="canManage" scope="col" class="px-3 py-2.5 font-semibold">Status</th>
            <th
              v-if="canManage"
              scope="col"
              class="px-2 py-2.5 text-right font-semibold xl:px-3"
            >
              Actions
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <SkeletonRows v-if="reworksLoading" :rows="4" :cols="canManage ? 8 : 6" />
          <tr v-else-if="filteredReworks.length === 0">
            <td :colspan="canManage ? 8 : 6">
              <EmptyState
                :icon="Wrench"
                :title="hasActiveFilters ? 'No matching rework requests' : 'No rework requests'"
                :description="
                  hasActiveFilters
                    ? 'Try a different search, status, defect type or date.'
                    : 'Requests appear here when a quality inspection is sent back for rework.'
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
              v-for="rework in filteredReworks"
              :key="rework.id"
              class="transition-colors hover:bg-surface-muted/60"
            >
              <td class="px-3 py-3">
                <div class="flex items-center gap-2">
                  <p class="font-medium text-fg tabular-nums">#{{ rework.id }}</p>
                  <Badge :tone="severityTone(rework.defectLevel)">
                    {{ rework.defectLevel }}
                  </Badge>
                </div>
                <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle min-[1440px]:hidden">
                  {{ rework.affectedComponent || 'No component recorded' }}
                </p>
              </td>
              <td class="px-3 py-3">
                <p class="whitespace-nowrap font-medium text-fg">{{ rework.workOrder || '—' }}</p>
                <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle">
                  {{ rework.product || 'No product' }}
                </p>
              </td>
              <td class="px-3 py-3">
                <p class="text-fg-muted">{{ rework.defectType || '—' }}</p>
                <p
                  v-if="rework.description"
                  class="mt-0.5 line-clamp-1 max-w-[18rem] text-xs text-fg-subtle"
                >
                  {{ rework.description }}
                </p>
              </td>
              <td
                class="hidden max-w-[14rem] px-3 py-3 text-fg-muted min-[1440px]:table-cell"
              >
                <p class="truncate">{{ rework.affectedComponent || '—' }}</p>
              </td>
              <td class="hidden px-3 py-3 lg:table-cell">
                <template v-if="canManage">
                  <label :for="`rework-assignee-${rework.id}`" class="sr-only">
                    Assign rework {{ rework.id }}
                  </label>
                  <select
                    :id="`rework-assignee-${rework.id}`"
                    :value="rework.assignedTo ?? ''"
                    class="h-9 w-40 rounded-control border border-line bg-surface px-2 text-sm text-fg focus-visible:border-accent focus-visible:ring-2 focus-visible:ring-accent/30 focus-visible:outline-none"
                    @change="assignRework(rework, $event)"
                  >
                    <option value="">Unassigned</option>
                    <option v-for="employee in employees" :key="employee.id" :value="employee.name">
                      {{ employee.name }}
                    </option>
                  </select>
                </template>
                <span v-else class="text-fg-muted">{{ rework.assignedTo || 'Unassigned' }}</span>
              </td>
              <td class="hidden whitespace-nowrap px-3 py-3 text-fg-muted xl:table-cell">
                {{ formatDate(rework.dueDate) }}
              </td>
              <td v-if="canManage" class="px-3 py-3">
                <Badge :tone="rework.status === 'Open' ? 'warning' : 'success'" dot>
                  {{ rework.status }}
                </Badge>
              </td>
              <td v-if="canManage" class="px-2 py-3 xl:px-3">
                <div class="flex justify-end">
                  <IconButton
                    :label="
                      rework.status === 'Open'
                        ? `Mark rework ${rework.id} complete`
                        : `Reopen rework ${rework.id}`
                    "
                    size="sm"
                    :disabled="togglingId === rework.id"
                    :class="
                      rework.status === 'Open'
                        ? 'text-success hover:bg-success-soft hover:text-success'
                        : 'text-fg-muted hover:bg-surface-muted hover:text-fg'
                    "
                    @click="toggleStatus(rework)"
                  >
                    <CheckCircle2 v-if="rework.status === 'Open'" class="size-4" aria-hidden="true" />
                    <CircleDashed v-else class="size-4" aria-hidden="true" />
                  </IconButton>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- Mobile cards -->
    <div class="mt-3 xl:hidden">
      <div v-if="reworksLoading" class="grid gap-3" aria-hidden="true">
        <div
          v-for="n in 3"
          :key="n"
          class="animate-pulse rounded-card border border-line bg-surface p-4"
        >
          <div class="h-4 w-1/3 rounded bg-surface-muted" />
          <div class="mt-2 h-3 w-2/3 rounded bg-surface-muted" />
          <div class="mt-4 h-3 w-1/2 rounded bg-surface-muted" />
        </div>
      </div>

      <EmptyState
        v-else-if="filteredReworks.length === 0"
        :icon="Wrench"
        :title="hasActiveFilters ? 'No matching rework requests' : 'No rework requests'"
        :description="
          hasActiveFilters
            ? 'Try a different search, status, defect type or date.'
            : 'Requests appear here when a quality inspection is sent back for rework.'
        "
      >
        <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
          Clear filters
        </Button>
      </EmptyState>

      <ul v-else class="grid gap-3">
        <li
          v-for="rework in filteredReworks"
          :key="rework.id"
          class="rounded-card border border-line bg-surface p-4"
        >
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-2">
                <p class="text-sm font-semibold text-fg tabular-nums">#{{ rework.id }}</p>
                <Badge :tone="severityTone(rework.defectLevel)">{{ rework.defectLevel }}</Badge>
              </div>
              <p class="mt-1 text-xs text-fg-subtle">
                {{ rework.workOrder || '—' }} · {{ rework.product || 'No product' }}
              </p>
            </div>
            <Badge v-if="canManage" :tone="rework.status === 'Open' ? 'warning' : 'success'" dot>
              {{ rework.status }}
            </Badge>
          </div>

          <p class="mt-2 text-sm text-fg">{{ rework.defectType || 'No defect type' }}</p>
          <p v-if="rework.description" class="mt-1 line-clamp-2 text-xs text-fg-muted">
            {{ rework.description }}
          </p>

          <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
            <div class="min-w-0">
              <dt class="text-fg-subtle">Component</dt>
              <dd class="mt-0.5 truncate font-medium text-fg">
                {{ rework.affectedComponent || '—' }}
              </dd>
            </div>
            <div>
              <dt class="text-fg-subtle">Updated</dt>
              <dd class="mt-0.5 font-medium text-fg">{{ formatDate(rework.dueDate) }}</dd>
            </div>
          </dl>

          <div v-if="canManage" class="mt-3 space-y-2">
            <div>
              <label :for="`rework-card-assignee-${rework.id}`" class="text-xs text-fg-subtle">
                Assigned to
              </label>
              <select
                :id="`rework-card-assignee-${rework.id}`"
                :value="rework.assignedTo ?? ''"
                :class="[controlClasses, 'mt-1']"
                @change="assignRework(rework, $event)"
              >
                <option value="">Unassigned</option>
                <option v-for="employee in employees" :key="employee.id" :value="employee.name">
                  {{ employee.name }}
                </option>
              </select>
            </div>

            <Button
              variant="secondary"
              size="sm"
              block
              :loading="togglingId === rework.id"
              @click="toggleStatus(rework)"
            >
              <template #icon>
                <CheckCircle2 v-if="rework.status === 'Open'" class="size-4" aria-hidden="true" />
                <CircleDashed v-else class="size-4" aria-hidden="true" />
              </template>
              {{ rework.status === 'Open' ? 'Mark complete' : 'Reopen request' }}
            </Button>
          </div>

          <p v-else class="mt-3 text-xs text-fg-subtle">
            Assigned to {{ rework.assignedTo || 'nobody yet' }}
          </p>
        </li>
      </ul>
    </div>
  </Popup>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  CheckCircle2,
  CircleAlert,
  CircleDashed,
  Search,
  Wrench,
  X,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { useReworkStore, type Rework } from '@/stores/useRework'
import { useEmployeeStore } from '@/stores/useEmployee'
import { useUserStore } from '@/stores/user'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

defineProps<{
  showReworkPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits<{
  (event: 'update:showReworkPopup', value: boolean): void
}>()

const userStore = useUserStore()
const canManage = computed(() => userStore.user?.role === 'Production Manager')

const reworkStore = useReworkStore()
const employeeStore = useEmployeeStore()

const reworks = computed(() => reworkStore.reworks)
const employees = computed(() => employeeStore.employees)

const reworksLoading = ref(false)
const listError = ref('')
const togglingId = ref<string | null>(null)

const searchQuery = ref('')
const statusFilter = ref('All')
const defectFilter = ref('All')
const dateFilter = ref('')

const KNOWN_DEFECT_TYPES = ['Material Flaw', 'Dimension Error', 'Assembly Fault']

const defectOptions = computed(() => {
  const types = new Set(KNOWN_DEFECT_TYPES)
  reworks.value.forEach((rework) => {
    if (rework.defectType) types.add(rework.defectType)
  })
  return Array.from(types).sort((a, b) => a.localeCompare(b))
})

const hasActiveFilters = computed(
  () =>
    searchQuery.value.trim() !== '' ||
    statusFilter.value !== 'All' ||
    defectFilter.value !== 'All' ||
    dateFilter.value !== '',
)

const openCount = computed(
  () => reworks.value.filter((rework) => rework.status === 'Open').length,
)
const completedCount = computed(
  () => reworks.value.filter((rework) => rework.status === 'Completed').length,
)

const filteredReworks = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()

  return reworks.value.filter((rework) => {
    if (statusFilter.value !== 'All' && rework.status !== statusFilter.value) return false
    if (defectFilter.value !== 'All' && rework.defectType !== defectFilter.value) return false
    if (dateFilter.value && rework.dueDate !== dateFilter.value) return false
    if (!query) return true

    return [rework.workOrder, rework.product, rework.affectedComponent, rework.description].some(
      (value) => (value ?? '').toLowerCase().includes(query),
    )
  })
})

const severityTone = (level: Rework['defectLevel']): BadgeTone => {
  switch (level) {
    case 'Critical':
      return 'danger'
    case 'Major':
      return 'warning'
    default:
      return 'neutral'
  }
}

const formatDate = (value: string) => {
  if (!value) return '—'
  const date = new Date(`${value}T00:00:00`)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(date)
}

const clearFilters = () => {
  searchQuery.value = ''
  statusFilter.value = 'All'
  defectFilter.value = 'All'
  dateFilter.value = ''
}

const loadReworks = async () => {
  reworksLoading.value = true
  listError.value = ''
  try {
    await reworkStore.fetchReworks()
  } catch (error) {
    console.error('Failed to fetch rework requests:', error)
    listError.value = reworkStore.error || 'Failed to load rework requests.'
  } finally {
    reworksLoading.value = false
  }
}

const toggleStatus = async (rework: Rework) => {
  if (togglingId.value) return

  const nextStatus: Rework['status'] = rework.status === 'Open' ? 'Completed' : 'Open'
  togglingId.value = rework.id
  try {
    await reworkStore.updateRework(rework.id, { status: nextStatus })
    toast.success(
      nextStatus === 'Completed' ? 'Rework completed' : 'Rework reopened',
      `#${rework.id}${rework.product ? ` · ${rework.product}` : ''}`,
    )
  } catch (error) {
    console.error('Failed to update rework status:', error)
    toast.error('Could not update the rework', 'The previous status was restored.')
  } finally {
    togglingId.value = null
  }
}

const assignRework = async (rework: Rework, event: Event) => {
  const value = (event.target as HTMLSelectElement).value
  try {
    await reworkStore.updateRework(rework.id, { assignedTo: value || null })
    toast.success(
      value ? 'Rework assigned' : 'Rework unassigned',
      value ? `${value} · #${rework.id}` : `#${rework.id}`,
    )
  } catch (error) {
    console.error('Failed to assign rework:', error)
    toast.error('Could not update the assignment', 'Please try again.')
  }
}

onMounted(() => {
  loadReworks()
})
</script>
