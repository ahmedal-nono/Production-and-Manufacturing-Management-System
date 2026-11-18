<template>
  <div>
    <Popup
      modern
      :embedded="embedded"
      :visible="showProductionLinesPopup"
      @update:visible="(value: boolean) => emitEvent('update:showProductionLinesPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:w-72">
            <label for="line-search" class="sr-only">Search production lines</label>
            <Search
              class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="line-search"
              v-model="searchQuery"
              type="search"
              placeholder="Search name, shift or work center"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="line-status-filter" class="sr-only">Filter by status</label>
            <select id="line-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="all">All statuses</option>
              <option value="Active">Active</option>
              <option value="Maintenance">Maintenance</option>
              <option value="Inactive">Inactive</option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openAddDialog">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          New line
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="loading">Loading production lines…</template>
          <template v-else>
            Showing {{ filteredLines.length }} of {{ productionLines.length }}
            {{ productionLines.length === 1 ? 'line' : 'lines' }}
            <template v-if="productionLines.length"> · {{ activeCount }} active</template>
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
        <Button variant="secondary" size="sm" @click="fetchProductionLines">Retry</Button>
      </div>

      <!-- Desktop table -->
      <div v-else class="mt-3">
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-left text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">Line</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
                <th scope="col" class="px-3 py-2.5 text-right font-semibold">Capacity</th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">Shift</th>
                <th scope="col" class="px-3 py-2.5 text-right font-semibold">OEE target</th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  Maintenance
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  Work centers
                </th>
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
              <SkeletonRows v-if="loading" :rows="4" :cols="canManage ? 8 : 7" />
              <tr v-else-if="filteredLines.length === 0">
                <td :colspan="canManage ? 8 : 7">
                  <EmptyState
                    :icon="Factory"
                    :title="hasActiveFilters ? 'No matching production lines' : 'No production lines'"
                    :description="
                      hasActiveFilters
                        ? 'Try a different search term or status.'
                        : 'Production lines group the work centers and shifts that build each order.'
                    "
                  >
                    <Button
                      v-if="hasActiveFilters"
                      variant="secondary"
                      size="sm"
                      @click="clearFilters"
                    >
                      Clear filters
                    </Button>
                    <Button v-else-if="canManage" size="sm" @click="openAddDialog">
                      New line
                    </Button>
                  </EmptyState>
                </td>
              </tr>
              <template v-else>
                <tr
                  v-for="line in filteredLines"
                  :key="line.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">{{ line.line_name }}</p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle lg:hidden">
                      {{ line.preferred_shift }} shift<template v-if="line.work_centers?.length">
                        · {{ formatWorkCenters(line.work_centers) }}</template
                      >
                    </p>
                    <p class="mt-0.5 line-clamp-1 hidden text-xs text-fg-subtle lg:block xl:hidden">
                      {{ formatWorkCenters(line.work_centers) }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">
                      {{ line.maintenance_schedule }} maintenance
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(line.status)" dot>{{ line.status }}</Badge>
                  </td>
                  <td class="px-3 py-3 text-right text-fg-muted tabular-nums">
                    {{ line.capacity_limit }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                    {{ line.preferred_shift }}
                  </td>
                  <td class="px-3 py-3 text-right text-fg-muted tabular-nums">
                    {{ line.oee_target }}%
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                    {{ line.maintenance_schedule }}
                  </td>
                  <td class="hidden max-w-[16rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">{{ formatWorkCenters(line.work_centers) }}</p>
                  </td>
                  <td v-if="canManage" class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="`Edit ${line.line_name}`"
                        size="sm"
                        @click="openEditDialog(line)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="`Delete ${line.line_name}`"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="deleteProductionLine(line)"
                      >
                        <Trash2 class="size-4" aria-hidden="true" />
                      </IconButton>
                    </div>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <!-- Mobile cards -->
        <div class="md:hidden">
          <div v-if="loading" class="grid gap-3" aria-hidden="true">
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
            v-else-if="filteredLines.length === 0"
            :icon="Factory"
            :title="hasActiveFilters ? 'No matching production lines' : 'No production lines'"
            :description="
              hasActiveFilters
                ? 'Try a different search term or status.'
                : 'Production lines group the work centers and shifts that build each order.'
            "
          >
            <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
              Clear filters
            </Button>
            <Button v-else-if="canManage" size="sm" @click="openAddDialog">New line</Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="line in filteredLines"
              :key="line.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-fg">{{ line.line_name }}</p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{ formatWorkCenters(line.work_centers) }}
                  </p>
                </div>
                <Badge :tone="statusTone(line.status)" dot>{{ line.status }}</Badge>
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">Capacity</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ line.capacity_limit }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">OEE target</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ line.oee_target }}%</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">Shift</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ line.preferred_shift }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">Maintenance</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ line.maintenance_schedule }}</dd>
                </div>
              </dl>

              <div v-if="canManage" class="mt-3 grid grid-cols-2 gap-2">
                <Button variant="secondary" size="sm" @click="openEditDialog(line)">Edit</Button>
                <Button variant="danger" size="sm" @click="deleteProductionLine(line)">Delete</Button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </Popup>

    <!-- Add / edit dialog -->
    <Popup
      modern
      :title="editingLineId ? 'Edit production line' : 'New production line'"
      size="lg"
      :visible="showFormDialog"
      @update:visible="closeFormDialog"
    >
      <form id="line-form" class="space-y-4" novalidate @submit.prevent="submitForm">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Line name" html-for="line-name" required :error="formErrors.line_name">
            <input
              id="line-name"
              v-model="form.line_name"
              type="text"
              maxlength="255"
              placeholder="Electronics Assembly"
              :class="controlClasses"
              :aria-invalid="formErrors.line_name ? true : undefined"
              @input="clearFormError('line_name')"
            />
          </Field>

          <Field label="Status" html-for="line-status" required :error="formErrors.status">
            <select
              id="line-status"
              v-model="form.status"
              :class="controlClasses"
              :aria-invalid="formErrors.status ? true : undefined"
              @change="clearFormError('status')"
            >
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </Field>

          <Field
            label="Capacity limit"
            html-for="line-capacity"
            required
            hint="Units this line can run per shift."
            :error="formErrors.capacity_limit"
          >
            <input
              id="line-capacity"
              v-model="form.capacity_limit"
              type="number"
              inputmode="numeric"
              min="1"
              step="1"
              placeholder="50"
              :class="controlClasses"
              :aria-invalid="formErrors.capacity_limit ? true : undefined"
              @input="clearFormError('capacity_limit')"
            />
          </Field>

          <Field
            label="OEE target"
            html-for="line-oee"
            required
            hint="Overall equipment effectiveness, 0–100%."
            :error="formErrors.oee_target"
          >
            <input
              id="line-oee"
              v-model="form.oee_target"
              type="number"
              inputmode="numeric"
              min="0"
              max="100"
              step="1"
              placeholder="90"
              :class="controlClasses"
              :aria-invalid="formErrors.oee_target ? true : undefined"
              @input="clearFormError('oee_target')"
            />
          </Field>

          <Field
            label="Maintenance schedule"
            html-for="line-maintenance"
            required
            :error="formErrors.maintenance_schedule"
          >
            <select
              id="line-maintenance"
              v-model="form.maintenance_schedule"
              :class="controlClasses"
              :aria-invalid="formErrors.maintenance_schedule ? true : undefined"
              @change="clearFormError('maintenance_schedule')"
            >
              <option v-for="option in maintenanceOptions" :key="option" :value="option">
                {{ option }}
              </option>
            </select>
          </Field>

          <Field
            label="Preferred shift"
            html-for="line-shift"
            required
            :error="formErrors.preferred_shift"
          >
            <select
              id="line-shift"
              v-model="form.preferred_shift"
              :class="controlClasses"
              :aria-invalid="formErrors.preferred_shift ? true : undefined"
              @change="clearFormError('preferred_shift')"
            >
              <option v-for="shift in shiftOptions" :key="shift" :value="shift">
                {{ shift }}
              </option>
            </select>
          </Field>
        </div>

        <fieldset class="min-w-0">
          <legend class="text-sm font-medium text-fg">Work centers</legend>
          <p class="mt-0.5 text-sm text-fg-muted">
            Pick the work centers this line can route work to.
          </p>

          <p v-if="workCentersLoading" class="mt-2 text-sm text-fg-muted">
            Loading work centers…
          </p>
          <div
            v-else-if="workCentersError"
            class="mt-2 flex flex-wrap items-center gap-2 text-sm text-danger"
          >
            <span>{{ workCentersError }}</span>
            <Button variant="secondary" size="sm" @click="fetchWorkCenters">Retry</Button>
          </div>
          <p v-else-if="!workCenters.length" class="mt-2 text-sm text-fg-muted">
            No work centers available yet.
          </p>
          <div v-else class="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <label
              v-for="center in workCenters"
              :key="center.id"
              class="flex cursor-pointer items-center gap-2.5 rounded-control border px-3 py-2.5 text-sm transition-colors focus-within:ring-2 focus-within:ring-accent/30"
              :class="
                form.work_centers.includes(center.id)
                  ? 'border-accent/60 bg-accent-soft text-fg'
                  : 'border-line bg-surface text-fg-muted hover:bg-surface-muted hover:text-fg'
              "
            >
              <input
                v-model="form.work_centers"
                type="checkbox"
                :value="center.id"
                class="size-4 shrink-0 rounded border-line accent-accent"
              />
              <span class="min-w-0 flex-1 truncate">{{ center.name }}</span>
              <span v-if="center.code" class="text-xs text-fg-subtle">{{ center.code }}</span>
            </label>
          </div>
        </fieldset>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeFormDialog">Cancel</Button>
          <Button type="submit" form="line-form" :loading="saving">
            {{ editingLineId ? 'Save changes' : 'Create line' }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import axios from 'axios'
import { CircleAlert, Factory, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface ProductionLine {
  id: number
  line_name: string
  capacity_limit: number
  maintenance_schedule: string
  preferred_shift: string
  status: string
  oee_target: number
  work_centers?: number[]
}

interface WorkCenter {
  id: number
  name: string
  code?: string
}

interface LineForm {
  line_name: string
  capacity_limit: string
  oee_target: string
  status: string
  maintenance_schedule: string
  preferred_shift: string
  work_centers: number[]
}

defineProps<{
  showProductionLinesPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits<{
  (event: 'update:showProductionLinesPopup', value: boolean): void
}>()

const LINES_URL = `${baseApiUrl}/production-lines/`
const WORK_CENTERS_URL = `${baseApiUrl}/workcentre/workcenters/`

const userStore = useUserStore()
const canManage = computed(() => userStore.user?.role === 'Production Manager')

const productionLines = ref<ProductionLine[]>([])
const workCenters = ref<WorkCenter[]>([])
const loading = ref(false)
const workCentersLoading = ref(false)
const listError = ref('')
const workCentersError = ref('')

const searchQuery = ref('')
const statusFilter = ref('all')

const showFormDialog = ref(false)
const editingLineId = ref<number | null>(null)
const saving = ref(false)
const formErrors = ref<Record<string, string>>({})

const emptyForm = (): LineForm => ({
  line_name: '',
  capacity_limit: '',
  oee_target: '',
  status: 'Active',
  maintenance_schedule: 'Weekly',
  preferred_shift: 'Morning',
  work_centers: [],
})

const form = reactive<LineForm>(emptyForm())

const hasActiveFilters = computed(
  () => searchQuery.value.trim() !== '' || statusFilter.value !== 'all',
)

const SHIFT_OPTIONS = ['Morning', 'Afternoon', 'Evening', 'Night']
const MAINTENANCE_OPTIONS = ['Weekly', 'Bi-weekly', 'Monthly']

// Keep any value that already exists in the data available (e.g. "Day"), so
// editing a line never silently rewrites it to a different shift.
const withCurrentValue = (options: string[], current: string) =>
  current && !options.includes(current) ? [current, ...options] : options

const shiftOptions = computed(() => withCurrentValue(SHIFT_OPTIONS, form.preferred_shift))
const maintenanceOptions = computed(() =>
  withCurrentValue(MAINTENANCE_OPTIONS, form.maintenance_schedule),
)

const activeCount = computed(
  () => productionLines.value.filter((line) => line.status === 'Active').length,
)

const workCenterName = (id: number) => workCenters.value.find((center) => center.id === id)?.name

const formatWorkCenters = (ids?: number[]) => {
  if (!ids?.length) return 'No work centers'
  const names = ids.map(workCenterName).filter(Boolean)
  return names.length ? names.join(', ') : 'No work centers'
}

const filteredLines = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  const status = statusFilter.value.toLowerCase()

  return productionLines.value.filter((line) => {
    if (status !== 'all' && (line.status || '').toLowerCase() !== status) return false
    if (!query) return true

    const centerNames = (line.work_centers ?? []).map(workCenterName).filter(Boolean)
    return [line.line_name, line.preferred_shift, line.maintenance_schedule, ...centerNames].some(
      (value) => (value ?? '').toLowerCase().includes(query),
    )
  })
})

const statusTone = (status: string): BadgeTone => {
  switch ((status || '').toLowerCase()) {
    case 'active':
      return 'success'
    case 'maintenance':
      return 'warning'
    case 'inactive':
      return 'neutral'
    default:
      return 'neutral'
  }
}

const clearFilters = () => {
  searchQuery.value = ''
  statusFilter.value = 'all'
}

const fetchProductionLines = async () => {
  loading.value = true
  listError.value = ''
  try {
    const { data } = await axios.get(LINES_URL)
    productionLines.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Failed to fetch production lines:', error)
    listError.value = 'Failed to load production lines.'
  } finally {
    loading.value = false
  }
}

const fetchWorkCenters = async () => {
  workCentersLoading.value = true
  workCentersError.value = ''
  try {
    const { data } = await axios.get(WORK_CENTERS_URL)
    workCenters.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Failed to fetch work centers:', error)
    workCentersError.value = 'Could not load work centers.'
  } finally {
    workCentersLoading.value = false
  }
}

const resetForm = (source?: ProductionLine) => {
  Object.assign(
    form,
    source
      ? {
          line_name: source.line_name ?? '',
          capacity_limit: String(source.capacity_limit ?? ''),
          oee_target: String(source.oee_target ?? ''),
          status: source.status || 'Active',
          maintenance_schedule: source.maintenance_schedule || 'Weekly',
          preferred_shift: source.preferred_shift || 'Morning',
          work_centers: [...(source.work_centers ?? [])],
        }
      : emptyForm(),
  )
}

const clearFormError = (field: string) => {
  delete formErrors.value[field]
}

const openAddDialog = () => {
  editingLineId.value = null
  formErrors.value = {}
  resetForm()
  showFormDialog.value = true
}

const openEditDialog = (line: ProductionLine) => {
  editingLineId.value = line.id
  formErrors.value = {}
  resetForm(line)
  showFormDialog.value = true
}

const closeFormDialog = () => {
  showFormDialog.value = false
  formErrors.value = {}
}

const validateForm = () => {
  const errors: Record<string, string> = {}
  const name = form.line_name.trim()
  if (!name) errors.line_name = 'Line name is required'

  const capacity = Number(form.capacity_limit)
  if (form.capacity_limit === '') errors.capacity_limit = 'Capacity limit is required'
  else if (!Number.isInteger(capacity) || capacity < 1) {
    errors.capacity_limit = 'Enter a whole number of at least 1'
  }

  const oee = Number(form.oee_target)
  if (form.oee_target === '') errors.oee_target = 'OEE target is required'
  else if (!Number.isInteger(oee) || oee < 0 || oee > 100) {
    errors.oee_target = 'Enter a whole number between 0 and 100'
  }

  return errors
}

const applyApiErrors = (data: unknown) => {
  if (!data || typeof data !== 'object') return
  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    formErrors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const submitForm = async () => {
  if (saving.value) return

  formErrors.value = validateForm()
  if (Object.keys(formErrors.value).length) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
    return
  }

  saving.value = true
  const payload = {
    line_name: form.line_name.trim(),
    capacity_limit: Number(form.capacity_limit),
    oee_target: Number(form.oee_target),
    status: form.status,
    maintenance_schedule: form.maintenance_schedule,
    preferred_shift: form.preferred_shift,
    work_centers: form.work_centers,
  }

  try {
    if (editingLineId.value) {
      const { data } = await axios.put(`${LINES_URL}${editingLineId.value}/`, payload)
      const index = productionLines.value.findIndex((line) => line.id === editingLineId.value)
      if (index !== -1) productionLines.value[index] = data
      toast.success('Production line updated', payload.line_name)
    } else {
      const { data } = await axios.post(LINES_URL, payload)
      productionLines.value.push(data)
      toast.success('Production line created', payload.line_name)
    }
    showFormDialog.value = false
  } catch (error: any) {
    console.error('Failed to save production line:', error)
    applyApiErrors(error?.response?.data)
    toast.error('Could not save the production line', 'Please check the highlighted fields.')
  } finally {
    saving.value = false
  }
}

const deleteProductionLine = async (line: ProductionLine) => {
  const confirmed = await confirmAction({
    title: 'Delete production line?',
    message: `“${line.line_name}” will be removed permanently.`,
    confirmLabel: 'Delete line',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = productionLines.value.findIndex((row) => row.id === line.id)
  if (index === -1) return
  const removed = productionLines.value[index]
  productionLines.value.splice(index, 1)

  try {
    await axios.delete(`${LINES_URL}${line.id}/`)
    toast.success('Production line deleted', line.line_name)
  } catch (error) {
    console.error('Failed to delete production line:', error)
    if (removed) productionLines.value.splice(index, 0, removed)
    toast.error('Could not delete the production line', 'It was restored — please try again.')
  }
}

onMounted(() => {
  fetchProductionLines()
  fetchWorkCenters()
})
</script>
