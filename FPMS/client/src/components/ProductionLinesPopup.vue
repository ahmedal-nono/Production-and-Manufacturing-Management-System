<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showProductionLinesPopup"
      @update:visible="(value: boolean) => emitEvent('update:showProductionLinesPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:w-72">
            <label for="line-search" class="sr-only">{{ t('productionLines.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="line-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('productionLines.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="line-status-filter" class="sr-only">{{ t('productionLines.filterStatus') }}</label>
            <select id="line-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="all">{{ t('common.allStatuses') }}</option>
              <option value="Active">{{ t('enums.activeStatus.active') }}</option>
              <option value="Maintenance">{{ t('enums.activeStatus.maintenance') }}</option>
              <option value="Inactive">{{ t('enums.activeStatus.inactive') }}</option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openAddDialog">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('productionLines.new') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="loading">{{ t('productionLines.loading') }}</template>
          <template v-else>
            {{
              t(
                'productionLines.showing',
                { shown: filteredLines.length, total: productionLines.length },
                productionLines.length,
              )
            }}
            <template v-if="productionLines.length">
              {{ t('productionLines.activeSuffix', { count: activeCount }) }}
            </template>
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('productionLines.clearFilters') }}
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
        <Button variant="secondary" size="sm" @click="fetchProductionLines">{{ t('productionLines.retry') }}</Button>
      </div>

      <!-- Desktop table -->
      <div v-else class="mt-3">
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionLines.columns.line') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionLines.columns.status') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('productionLines.columns.capacity') }}</th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">{{ t('productionLines.columns.shift') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('productionLines.columns.oee') }}</th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  {{ t('productionLines.columns.maintenance') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  {{ t('productionLines.columns.workCenters') }}
                </th>
                <th
                  v-if="canManage"
                  scope="col"
                  class="px-2 py-2.5 text-end font-semibold xl:px-3"
                >
                  {{ t('productionLines.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <SkeletonRows v-if="loading" :rows="4" :cols="canManage ? 8 : 7" />
              <tr v-else-if="filteredLines.length === 0">
                <td :colspan="canManage ? 8 : 7">
                  <EmptyState
                    :icon="Factory"
                    :title="
                      hasActiveFilters
                        ? t('productionLines.emptyMatchTitle')
                        : t('productionLines.emptyTitle')
                    "
                    :description="
                      hasActiveFilters
                        ? t('productionLines.emptyMatchHint')
                        : t('productionLines.emptyHint')
                    "
                  >
                    <Button
                      v-if="hasActiveFilters"
                      variant="secondary"
                      size="sm"
                      @click="clearFilters"
                    >
                      {{ t('productionLines.clearFilters') }}
                    </Button>
                    <Button v-else-if="canManage" size="sm" @click="openAddDialog">
                      {{ t('productionLines.new') }}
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
                    <p class="font-medium text-fg">
                      <LocalizedText :en="line.line_name" :ar="line.line_name_ar" />
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle lg:hidden">
                      {{ shiftLabel(line) }}<template v-if="line.work_centers?.length">
                        · {{ formatWorkCenters(line.work_centers) }}</template
                      >
                    </p>
                    <p class="mt-0.5 line-clamp-1 hidden text-xs text-fg-subtle lg:block xl:hidden">
                      {{ formatWorkCenters(line.work_centers) }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">
                      {{ maintenanceLabel(line) }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(line.status)" dot>{{ statusLabel(line.status) }}</Badge>
                  </td>
                  <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                    {{ line.capacity_limit }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                    {{ shiftLabel(line) }}
                  </td>
                  <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                    {{ line.oee_target }}%
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                    {{ maintenanceLabel(line) }}
                  </td>
                  <td class="hidden max-w-[16rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">{{ formatWorkCenters(line.work_centers) }}</p>
                  </td>
                  <td v-if="canManage" class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="t('productionLines.editLabel', { name: pickLocalized(line.line_name, line.line_name_ar) })"
                        size="sm"
                        @click="openEditDialog(line)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="t('productionLines.deleteLabel', { name: pickLocalized(line.line_name, line.line_name_ar) })"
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
            :title="
              hasActiveFilters
                ? t('productionLines.emptyMatchTitle')
                : t('productionLines.emptyTitle')
            "
            :description="
              hasActiveFilters
                ? t('productionLines.emptyMatchHint')
                : t('productionLines.emptyHint')
            "
          >
            <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
              {{ t('productionLines.clearFilters') }}
            </Button>
            <Button v-else-if="canManage" size="sm" @click="openAddDialog">
              {{ t('productionLines.new') }}
            </Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="line in filteredLines"
              :key="line.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-fg">
                    <LocalizedText :en="line.line_name" :ar="line.line_name_ar" />
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{ formatWorkCenters(line.work_centers) }}
                  </p>
                </div>
                <Badge :tone="statusTone(line.status)" dot>{{ statusLabel(line.status) }}</Badge>
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">{{ t('productionLines.columns.capacity') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ line.capacity_limit }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionLines.columns.oee') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ line.oee_target }}%</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionLines.columns.shift') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ shiftLabel(line) }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionLines.columns.maintenance') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ maintenanceLabel(line) }}</dd>
                </div>
              </dl>

              <div v-if="canManage" class="mt-3 grid grid-cols-2 gap-2">
                <Button variant="secondary" size="sm" @click="openEditDialog(line)">
                  {{ t('actions.edit') }}
                </Button>
                <Button variant="danger" size="sm" @click="deleteProductionLine(line)">
                  {{ t('actions.delete') }}
                </Button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </Popup>

    <!-- Add / edit dialog -->
    <Popup
      :title="editingLineId ? t('productionLines.editTitle') : t('productionLines.createTitle')"
      size="lg"
      :visible="showFormDialog"
      @update:visible="closeFormDialog"
    >
      <form id="line-form" class="space-y-4" novalidate @submit.prevent="submitForm">
        <div class="grid gap-4 sm:grid-cols-2">
          <div class="min-w-0">
            <Field
              :label="t('productionLines.fields.name')"
              html-for="line-name"
              required
              :error="formErrors.line_name"
            >
              <input
                id="line-name"
                v-model="form.line_name"
                type="text"
                maxlength="255"
                dir="ltr"
                :placeholder="t('productionLines.placeholders.name')"
                :class="controlClasses"
                :aria-invalid="formErrors.line_name ? true : undefined"
                @input="clearFormError('line_name')"
              />
            </Field>
            <label for="line-name-ar" class="mt-2 mb-1 block text-xs font-medium text-fg-subtle">
              {{ t('common.arabic') }}
            </label>
            <input
              id="line-name-ar"
              v-model="form.line_name_ar"
              type="text"
              maxlength="255"
              dir="rtl"
              lang="ar"
              :class="controlClasses"
            />
          </div>

          <Field
            :label="t('productionLines.fields.status')"
            html-for="line-status"
            required
            :error="formErrors.status"
          >
            <select
              id="line-status"
              v-model="form.status"
              :class="controlClasses"
              :aria-invalid="formErrors.status ? true : undefined"
              @change="clearFormError('status')"
            >
              <option value="Active">{{ t('enums.activeStatus.active') }}</option>
              <option value="Inactive">{{ t('enums.activeStatus.inactive') }}</option>
            </select>
          </Field>

          <Field
            :label="t('productionLines.fields.capacity')"
            html-for="line-capacity"
            required
            :hint="t('productionLines.fields.capacityHint')"
            :error="formErrors.capacity_limit"
          >
            <input
              id="line-capacity"
              v-model="form.capacity_limit"
              type="number"
              inputmode="numeric"
              min="1"
              step="1"
              :placeholder="t('productionLines.placeholders.capacity')"
              :class="controlClasses"
              :aria-invalid="formErrors.capacity_limit ? true : undefined"
              @input="clearFormError('capacity_limit')"
            />
          </Field>

          <Field
            :label="t('productionLines.fields.oee')"
            html-for="line-oee"
            required
            :hint="t('productionLines.fields.oeeHint')"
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
              :placeholder="t('productionLines.placeholders.oee')"
              :class="controlClasses"
              :aria-invalid="formErrors.oee_target ? true : undefined"
              @input="clearFormError('oee_target')"
            />
          </Field>

          <Field
            :label="t('productionLines.fields.maintenance')"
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
                {{ enumLabel('maintenance', option) }}
              </option>
            </select>
          </Field>

          <Field
            :label="t('productionLines.fields.shift')"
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
                {{ enumLabel('shift', shift) }}
              </option>
            </select>
          </Field>
        </div>

        <fieldset class="min-w-0">
          <legend class="text-sm font-medium text-fg">
            {{ t('productionLines.fields.workCenters') }}
          </legend>
          <p class="mt-0.5 text-sm text-fg-muted">
            {{ t('productionLines.fields.workCentersHint') }}
          </p>

          <p v-if="workCentersLoading" class="mt-2 text-sm text-fg-muted">
            {{ t('productionLines.fields.loadingWorkCenters') }}
          </p>
          <div
            v-else-if="workCentersError"
            class="mt-2 flex flex-wrap items-center gap-2 text-sm text-danger"
          >
            <span>{{ workCentersError }}</span>
            <Button variant="secondary" size="sm" @click="fetchWorkCenters">
              {{ t('productionLines.retry') }}
            </Button>
          </div>
          <p v-else-if="!workCenters.length" class="mt-2 text-sm text-fg-muted">
            {{ t('productionLines.fields.noWorkCenters') }}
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
              <span class="min-w-0 flex-1 truncate">
                <LocalizedText :en="center.name" :ar="center.name_ar" :show-missing="false" />
              </span>
              <span v-if="center.code" class="text-xs text-fg-subtle">{{ center.code }}</span>
            </label>
          </div>
        </fieldset>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeFormDialog">
            {{ t('actions.cancel') }}
          </Button>
          <Button type="submit" form="line-form" :loading="saving">
            {{ editingLineId ? t('productionLines.saveChanges') : t('productionLines.create') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { CircleAlert, Factory, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'

const { t } = useI18n()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface ProductionLine {
  id: number
  line_name: string
  line_name_ar?: string
  capacity_limit: number
  maintenance_schedule: string
  maintenance_schedule_ar?: string
  preferred_shift: string
  preferred_shift_ar?: string
  status: string
  oee_target: number
  work_centers?: number[]
}

interface WorkCenter {
  id: number
  name: string
  name_ar?: string
  code?: string
}

interface LineForm {
  line_name: string
  line_name_ar: string
  capacity_limit: string
  oee_target: string
  status: string
  maintenance_schedule: string
  maintenance_schedule_ar: string
  preferred_shift: string
  preferred_shift_ar: string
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
  line_name_ar: '',
  capacity_limit: '',
  oee_target: '',
  status: 'Active',
  maintenance_schedule: 'Weekly',
  maintenance_schedule_ar: '',
  preferred_shift: 'Morning',
  preferred_shift_ar: '',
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
  if (!ids?.length) return t('productionLines.noWorkCenters')
  const names = ids.map(workCenterName).filter(Boolean)
  return names.length ? names.join(', ') : t('productionLines.noWorkCenters')
}

const shiftLabel = (line: ProductionLine) =>
  pickLocalized(line.preferred_shift, line.preferred_shift_ar) || '—'

const maintenanceLabel = (line: ProductionLine) =>
  pickLocalized(line.maintenance_schedule, line.maintenance_schedule_ar) || '—'

const statusLabel = (status: string) =>
  status === 'Active'
    ? t('enums.activeStatus.active')
    : status === 'Inactive'
      ? t('enums.activeStatus.inactive')
      : status === 'Maintenance'
        ? t('enums.activeStatus.maintenance')
        : status

const filteredLines = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  const status = statusFilter.value.toLowerCase()

  return productionLines.value.filter((line) => {
    if (status !== 'all' && (line.status || '').toLowerCase() !== status) return false
    if (!query) return true

    const centerNames = (line.work_centers ?? []).map(workCenterName).filter(Boolean)
    return [
      line.line_name,
      line.line_name_ar,
      line.preferred_shift,
      line.maintenance_schedule,
      ...centerNames,
    ].some(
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
    listError.value = t('productionLines.loadFailed')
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
    workCentersError.value = t('productionLines.workCentersFailed')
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
          line_name_ar: source.line_name_ar ?? '',
          capacity_limit: String(source.capacity_limit ?? ''),
          oee_target: String(source.oee_target ?? ''),
          status: source.status || 'Active',
          maintenance_schedule: source.maintenance_schedule || 'Weekly',
          maintenance_schedule_ar: source.maintenance_schedule_ar ?? '',
          preferred_shift: source.preferred_shift || 'Morning',
          preferred_shift_ar: source.preferred_shift_ar ?? '',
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
  if (!name) errors.line_name = t('productionLines.errors.nameRequired')

  const capacity = Number(form.capacity_limit)
  if (form.capacity_limit === '') errors.capacity_limit = t('productionLines.errors.capacityRequired')
  else if (!Number.isInteger(capacity) || capacity < 1) {
    errors.capacity_limit = t('productionLines.errors.capacityWhole')
  }

  const oee = Number(form.oee_target)
  if (form.oee_target === '') errors.oee_target = t('productionLines.errors.oeeRequired')
  else if (!Number.isInteger(oee) || oee < 0 || oee > 100) {
    errors.oee_target = t('productionLines.errors.oeeRange')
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
    toast.error(t('productionLines.errors.checkFields'), t('productionLines.errors.checkFieldsHint'))
    return
  }

  saving.value = true
  const payload = {
    line_name: form.line_name.trim(),
    line_name_ar: form.line_name_ar.trim(),
    capacity_limit: Number(form.capacity_limit),
    oee_target: Number(form.oee_target),
    status: form.status,
    maintenance_schedule: form.maintenance_schedule,
    maintenance_schedule_ar: form.maintenance_schedule_ar.trim(),
    preferred_shift: form.preferred_shift,
    preferred_shift_ar: form.preferred_shift_ar.trim(),
    work_centers: form.work_centers,
  }

  try {
    if (editingLineId.value) {
      const { data } = await axios.put(`${LINES_URL}${editingLineId.value}/`, payload)
      const index = productionLines.value.findIndex((line) => line.id === editingLineId.value)
      if (index !== -1) productionLines.value[index] = data
      toast.success(t('productionLines.updated'), pickLocalized(payload.line_name, payload.line_name_ar))
    } else {
      const { data } = await axios.post(LINES_URL, payload)
      productionLines.value.push(data)
      toast.success(t('productionLines.created'), pickLocalized(payload.line_name, payload.line_name_ar))
    }
    showFormDialog.value = false
  } catch (error: any) {
    console.error('Failed to save production line:', error)
    applyApiErrors(error?.response?.data)
    toast.error(t('productionLines.saveFailed'), t('validation.fixErrors'))
  } finally {
    saving.value = false
  }
}

const deleteProductionLine = async (line: ProductionLine) => {
  const confirmed = await confirmAction({
    title: t('productionLines.deleteTitle'),
    message: t('productionLines.deleteMessage', {
      name: pickLocalized(line.line_name, line.line_name_ar),
    }),
    confirmLabel: t('productionLines.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = productionLines.value.findIndex((row) => row.id === line.id)
  if (index === -1) return
  const removed = productionLines.value[index]
  productionLines.value.splice(index, 1)

  try {
    await axios.delete(`${LINES_URL}${line.id}/`)
    toast.success(t('productionLines.deleted'), pickLocalized(line.line_name, line.line_name_ar))
  } catch (error) {
    console.error('Failed to delete production line:', error)
    if (removed) productionLines.value.splice(index, 0, removed)
    toast.error(t('productionLines.deleteFailed'), t('productionLines.deleteRestored'))
  }
}

onMounted(() => {
  fetchProductionLines()
  fetchWorkCenters()
})
</script>
