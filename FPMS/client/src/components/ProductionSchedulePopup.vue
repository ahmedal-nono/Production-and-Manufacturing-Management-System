<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="props.showProductionSchedulePopup"
      @update:visible="(value: boolean) => emit('update:showProductionSchedulePopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:w-64">
            <label for="schedule-search" class="sr-only">{{ t('productionSchedule.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="schedule-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('productionSchedule.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="grid grid-cols-2 gap-2 sm:flex sm:items-center">
            <div class="sm:w-40">
              <label for="schedule-status" class="sr-only">{{ t('productionSchedule.filterStatus') }}</label>
              <select id="schedule-status" v-model="selectedStatus" :class="controlClasses">
                <option v-for="option in statusOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
            </div>

            <div class="sm:w-36">
              <label for="schedule-line" class="sr-only">{{ t('productionSchedule.filterLine') }}</label>
              <select id="schedule-line" v-model="selectedLine" :class="controlClasses">
                <option value="All Lines">{{ t('productionSchedule.allLines') }}</option>
                <option v-for="line in productionLines" :key="line.id" :value="String(line.id)">
                  {{ pickLocalized(line.line_name, line.line_name_ar) }}
                </option>
              </select>
            </div>
          </div>
        </div>

        <Button variant="secondary" class="w-full shrink-0 sm:w-auto" @click="fetchOrders">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          {{ t('productionSchedule.refresh') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="ordersLoading">{{ t('productionSchedule.loading') }}</template>
          <template v-else>
            {{
              t(
                'productionSchedule.showing',
                { shown: filteredOrders.length, total: orders.length },
                orders.length,
              )
            }}
            <template v-if="orders.length">
              · {{ t('productionSchedule.units', { count: totalUnits }, totalUnits) }}
            </template>
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('productionSchedule.clearFilters') }}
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
        <Button variant="secondary" size="sm" @click="fetchOrders">
          {{ t('productionSchedule.retry') }}
        </Button>
      </div>

      <div v-else class="mt-3">
        <!-- Desktop table -->
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionSchedule.columns.order') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionSchedule.columns.product') }}</th>
                <th scope="col" class="hidden px-3 py-2.5 text-end font-semibold lg:table-cell">
                  {{ t('productionSchedule.columns.qty') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionSchedule.columns.status') }}</th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                  {{ t('productionSchedule.columns.start') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                  {{ t('productionSchedule.columns.end') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                  {{ t('productionSchedule.columns.line') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('productionSchedule.columns.priority') }}</th>
                <th
                  v-if="canReschedule"
                  scope="col"
                  class="px-2 py-2.5 text-end font-semibold xl:px-3"
                >
                  <span class="sr-only">{{ t('productionSchedule.columns.actions') }}</span>
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <SkeletonRows v-if="ordersLoading" :rows="4" :cols="canReschedule ? 9 : 8" />
              <tr v-else-if="filteredOrders.length === 0">
                <td :colspan="canReschedule ? 9 : 8">
                  <EmptyState
                    :icon="CalendarClock"
                    :title="
                      hasActiveFilters
                        ? t('productionSchedule.emptyMatchTitle')
                        : t('productionSchedule.emptyTitle')
                    "
                    :description="
                      hasActiveFilters
                        ? t('productionSchedule.emptyMatchHint')
                        : t('productionSchedule.emptyHint')
                    "
                  >
                    <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                      {{ t('productionSchedule.clearFilters') }}
                    </Button>
                  </EmptyState>
                </td>
              </tr>
              <template v-else>
                <tr
                  v-for="order in filteredOrders"
                  :key="order.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <button
                      type="button"
                      class="inline-flex min-h-9 cursor-pointer items-center rounded-control text-start font-medium text-accent tabular-nums hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                      @click="showProductInfo(order)"
                    >
                      #{{ order.id }}
                    </button>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle lg:hidden">
                      {{ getProductName(order.product) }} ·
                      {{ t('productionSchedule.units', { count: order.quantity }, order.quantity) }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle 2xl:hidden">
                      {{ formatDateTime(order.start_date) }} → {{ formatDateTime(order.end_date) }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle lg:hidden">
                      {{ lineName(order.production_line) }}
                    </p>
                  </td>
                  <td class="max-w-[16rem] px-3 py-3">
                    <p class="truncate font-medium text-fg">{{ getProductName(order.product) }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle">
                      <LocalizedText :en="order.order_name" :ar="order.order_name_ar" />
                    </p>
                  </td>
                  <td class="hidden px-3 py-3 text-end text-fg-muted tabular-nums lg:table-cell">
                    {{ order.quantity }}
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(order.status)" dot>
                      {{ enumLabel('orderStatus', order.status) }}
                    </Badge>
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted 2xl:table-cell">
                    {{ formatDateTime(order.start_date) }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted 2xl:table-cell">
                    {{ formatDateTime(order.end_date) }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                    {{ lineName(order.production_line) }}
                  </td>
                  <td class="px-3 py-3">
                    <span
                      class="inline-flex items-center gap-1.5 text-xs font-medium"
                      :class="order.priority === 'High' ? 'text-danger' : 'text-fg-muted'"
                    >
                      <span
                        class="size-1.5 rounded-full"
                        :class="order.priority === 'High' ? 'bg-danger' : 'bg-fg-subtle'"
                        aria-hidden="true"
                      />
                      {{ enumLabel('priority', order.priority) }}
                    </span>
                  </td>
                  <td v-if="canReschedule" class="px-2 py-3 text-end xl:px-3">
                    <Button variant="secondary" size="sm" @click="openReschedulePopup(order)">
                      {{ t('productionSchedule.reschedule') }}
                    </Button>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <!-- Mobile cards -->
        <div class="md:hidden">
          <div v-if="ordersLoading" class="grid gap-3" aria-hidden="true">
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
            v-else-if="filteredOrders.length === 0"
            :icon="CalendarClock"
            :title="
              hasActiveFilters
                ? t('productionSchedule.emptyMatchTitle')
                : t('productionSchedule.emptyTitle')
            "
            :description="
              hasActiveFilters
                ? t('productionSchedule.emptyMatchHint')
                : t('productionSchedule.emptyHint')
            "
          >
            <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
              {{ t('productionSchedule.clearFilters') }}
            </Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="order in filteredOrders"
              :key="order.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <button
                    type="button"
                    class="inline-flex min-h-9 cursor-pointer items-center rounded-control text-start text-sm font-semibold text-accent tabular-nums hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                    @click="showProductInfo(order)"
                  >
                    {{ t('productionSchedule.orderLabel', { id: order.id }) }} ·
                    {{ pickLocalized(order.order_name, order.order_name_ar) }}
                  </button>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    {{ getProductName(order.product) }}
                  </p>
                </div>
                <Badge :tone="statusTone(order.status)" dot>
                  {{ enumLabel('orderStatus', order.status) }}
                </Badge>
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">{{ t('common.quantity') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ order.quantity }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionSchedule.columns.priority') }}</dt>
                  <dd
                    class="mt-0.5 font-medium"
                    :class="order.priority === 'High' ? 'text-danger' : 'text-fg'"
                  >
                    {{ enumLabel('priority', order.priority) }}
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionSchedule.columns.line') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">
                    {{ lineName(order.production_line) }}
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('productionSchedule.columns.start') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ formatDateTime(order.start_date) }}</dd>
                </div>
                <div class="col-span-2">
                  <dt class="text-fg-subtle">{{ t('productionSchedule.columns.end') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ formatDateTime(order.end_date) }}</dd>
                </div>
              </dl>

              <div v-if="canReschedule" class="mt-3">
                <Button
                  variant="secondary"
                  size="sm"
                  block
                  @click="openReschedulePopup(order)"
                >
                  {{ t('productionSchedule.reschedule') }}
                </Button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </Popup>

    <!-- Reschedule dialog -->
    <Popup
      :title="t('productionSchedule.rescheduleTitle')"
      size="sm"
      :visible="showReschedulePopup"
      @update:visible="showReschedulePopup = $event"
    >
      <form id="reschedule-form" class="space-y-4" novalidate @submit.prevent="submitReschedule">
        <div class="rounded-card border border-line bg-surface-muted p-3 text-sm">
          <p class="font-medium text-fg">
            {{ t('productionSchedule.orderLabel', { id: currentOrder?.id }) }} ·
            {{ pickLocalized(currentOrder?.order_name, currentOrder?.order_name_ar) }}
          </p>
          <p class="mt-1 text-fg-muted">
            {{
              t('productionSchedule.currentSchedule', {
                date: formatDateTime(currentOrder?.end_date ?? ''),
              })
            }}
          </p>
          <p class="mt-0.5 text-fg-muted">
            {{ lineName(currentOrder?.production_line) }}
          </p>
        </div>

        <Field
          :label="t('productionSchedule.fields.start')"
          html-for="reschedule-start"
          required
          :error="formErrors.start"
        >
          <input
            id="reschedule-start"
            v-model="newStartTime"
            type="datetime-local"
            :class="controlClasses"
            :aria-invalid="formErrors.start ? true : undefined"
            @input="clearFormError('start')"
          />
        </Field>

        <Field
          :label="t('productionSchedule.fields.end')"
          html-for="reschedule-end"
          required
          :error="formErrors.end"
        >
          <input
            id="reschedule-end"
            v-model="newEndTime"
            type="datetime-local"
            :class="controlClasses"
            :aria-invalid="formErrors.end ? true : undefined"
            @input="clearFormError('end')"
          />
        </Field>

        <Field
          :label="t('productionSchedule.fields.reason')"
          html-for="reschedule-reason"
          :hint="t('productionSchedule.fields.reasonHint')"
          :error="formErrors.reason"
        >
          <select
            id="reschedule-reason"
            v-model="reason"
            :class="controlClasses"
            @change="clearFormError('reason')"
          >
            <option value="">{{ t('productionSchedule.placeholders.selectReason') }}</option>
            <option v-for="item in reasons" :key="item" :value="item">
              {{ enumLabel('rescheduleReason', item) }}
            </option>
          </select>
        </Field>

        <Field :label="t('productionSchedule.fields.notes')" html-for="reschedule-note">
          <input
            id="reschedule-note"
            v-model="note"
            type="text"
            maxlength="255"
            :placeholder="t('productionSchedule.placeholders.notes')"
            :class="controlClasses"
          />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="isLoading" @click="showReschedulePopup = false">
            {{ t('productionSchedule.cancel') }}
          </Button>
          <Button type="submit" form="reschedule-form" :loading="isLoading">
            {{ t('productionSchedule.rescheduleSubmit') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Order detail dialog -->
    <Popup
      :title="t('productionSchedule.orderLabel', { id: selectedProductInfo?.orderId ?? '' })"
      size="md"
      :visible="showProductInfoPopup"
      @update:visible="showProductInfoPopup = $event"
    >
      <div v-if="selectedProductInfo" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="min-w-0">
            <p class="truncate text-lg font-semibold text-fg">{{ selectedProductInfo.productName }}</p>
            <p class="mt-0.5 text-sm text-fg-muted">
              {{ selectedProductInfo.line }} ·
              {{
                t(
                  'productionSchedule.units',
                  { count: selectedProductInfo.quantity },
                  selectedProductInfo.quantity,
                )
              }}
            </p>
          </div>
          <Badge :tone="statusTone(selectedProductInfo.status)" dot>
            {{ enumLabel('orderStatus', selectedProductInfo.status) }}
          </Badge>
        </div>

        <div>
          <div class="flex items-center justify-between text-xs text-fg-muted">
            <span>{{ t('productionSchedule.stageProgress') }}</span>
            <span class="font-medium tabular-nums">{{ selectedProductInfo.progress }}%</span>
          </div>
          <div
            class="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-surface-muted"
            role="progressbar"
            :aria-valuenow="selectedProductInfo.progress"
            aria-valuemin="0"
            aria-valuemax="100"
          >
            <div
              class="h-full rounded-full bg-accent transition-[width] duration-300"
              :style="{ width: `${selectedProductInfo.progress}%` }"
            />
          </div>
        </div>

        <ul class="grid gap-2 sm:grid-cols-2">
          <li
            v-for="stage in selectedProductInfo.stages"
            :key="stage.name"
            class="rounded-card border border-line bg-surface-muted/60 p-3"
          >
            <p class="text-sm font-medium text-fg">{{ stage.name }}</p>
            <p class="mt-0.5 text-xs text-fg-muted">
              {{ t('productionSchedule.assignedTo', { team: stage.team }) }}
            </p>
            <p class="mt-2">
              <Badge :tone="stage.status === 'Completed' ? 'success' : 'info'">
                {{ enumLabel('orderStatus', stage.status) }}
              </Badge>
            </p>
          </li>
        </ul>
      </div>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showProductInfoPopup = false">
            {{ t('productionSchedule.close') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  CalendarClock,
  CircleAlert,
  RefreshCw,
  Search,
  X,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { dateTime: formatDateTime } = useFormatters()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface ProductionOrder {
  id: number
  order_name: string
  order_name_ar?: string
  product: number
  quantity: number
  status: string
  start_date: string
  end_date: string
  production_line: number
  priority: string
}

interface Product {
  id: number
  name: string
  name_ar?: string
  sku: string
  category: string
  specifications: string
}

interface RescheduleRecord {
  id: number
  production_order: number
  new_start_time: string
  new_end_time: string
  reason_for_rescheduling: string
  notes: string
}

interface ProductInfo {
  orderId: number
  productName: string
  status: string
  line: string
  quantity: number
  progress: number
  stages: {
    name: string
    status: string
    team: string
  }[]
}

const props = defineProps<{
  showProductionSchedulePopup: boolean
  embedded?: boolean
}>()

const emit = defineEmits<{
  (event: 'update:showProductionSchedulePopup', value: boolean): void
}>()

const API_BASE_URL = `${baseApiUrl}/`

const userStore = useUserStore()
const canReschedule = computed(() =>
  ['Admin', 'Production Manager', 'Production Planner'].includes(userStore.user?.role ?? ''),
)

const orders = ref<ProductionOrder[]>([])
const products = ref<Product[]>([])
interface ProductionLineOption {
  id: number
  line_name: string
  line_name_ar?: string
}
const productionLines = ref<ProductionLineOption[]>([])
// Fetched for parity with the backend flow; the list is not surfaced in the UI.
const rescheduleRecords = ref<RescheduleRecord[]>([])
const selectedProductInfo = ref<ProductInfo | null>(null)

const showReschedulePopup = ref(false)
const showProductInfoPopup = ref(false)
const currentOrder = ref<ProductionOrder | null>(null)
const isLoading = ref(false)
const ordersLoading = ref(false)
const listError = ref('')
const formErrors = ref<Record<string, string>>({})

const statusOptions = computed(() => [
  { value: 'All Statuses', label: t('common.allStatuses') },
  ...['Pending', 'In Progress', 'Completed', 'Cancelled'].map((value) => ({
    value,
    label: enumLabel('orderStatus', value),
  })),
])
const selectedStatus = ref('All Statuses')
const selectedLine = ref('All Lines')
const searchQuery = ref('')

const newStartTime = ref('')
const newEndTime = ref('')
const reason = ref('')
const note = ref('')
const reasons = [
  'Machine Breakdown',
  'Material Shortage',
  'Staff Unavailable',
  'Power Outage',
  'Other',
]

const hasActiveFilters = computed(
  () => searchQuery.value.trim() !== '' || selectedStatus.value !== 'All Statuses' || selectedLine.value !== 'All Lines',
)

const filteredOrders = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()

  return orders.value.filter((order) => {
    const matchesStatus = selectedStatus.value === 'All Statuses' || order.status === selectedStatus.value
    const matchesLine =
      selectedLine.value === 'All Lines' || order.production_line?.toString() === selectedLine.value
    const matchesSearch =
      !query ||
      order.order_name.toLowerCase().includes(query) ||
      getProductName(order.product).toLowerCase().includes(query)

    return matchesStatus && matchesLine && matchesSearch
  })
})

const totalUnits = computed(() =>
  filteredOrders.value.reduce((sum, order) => sum + (order.quantity || 0), 0),
)

const formatDateForInput = (dateString: string) => {
  if (!dateString) return ''
  return dateString.slice(0, 16)
}

const getProductName = (productId: number) => {
  const product = products.value.find((item) => item.id === productId)
  return product
    ? pickLocalized(product.name, product.name_ar)
    : t('productionSchedule.unknownProduct')
}

const lineName = (id?: number | null) => {
  const line = productionLines.value.find((item) => item.id === id)
  if (line) return pickLocalized(line.line_name, line.line_name_ar)
  return id ? String(id) : '—'
}

const statusTone = (status: string): BadgeTone => {
  switch ((status || '').toLowerCase()) {
    case 'completed':
      return 'success'
    case 'in progress':
      return 'info'
    case 'cancelled':
      return 'danger'
    case 'pending':
      return 'warning'
    default:
      return 'neutral'
  }
}

const clearFilters = () => {
  searchQuery.value = ''
  selectedStatus.value = 'All Statuses'
  selectedLine.value = 'All Lines'
}

const calculateProgress = (order: ProductionOrder) => {
  switch (order.status) {
    case 'Pending':
      return 20
    case 'In Progress':
      return 60
    case 'Completed':
      return 100
    case 'Cancelled':
      return 0
    default:
      return 0
  }
}

const showProductInfo = async (order: ProductionOrder) => {
  selectedProductInfo.value = {
    orderId: order.id,
    productName: getProductName(order.product),
    status: order.status,
    line: lineName(order.production_line),
    quantity: order.quantity,
    progress: calculateProgress(order),
    stages: [],
  }
  showProductInfoPopup.value = true

  try {
    const { data } = await axios.get(`${API_BASE_URL}production-order-stages/`, {
      params: { production_order: order.id },
    })
    const rows = Array.isArray(data) ? data : []
    if (!selectedProductInfo.value || selectedProductInfo.value.orderId !== order.id) return
    const completed = rows.filter((stage: any) => stage.status === 'Completed').length
    selectedProductInfo.value = {
      ...selectedProductInfo.value,
      progress: rows.length
        ? Math.round((completed / rows.length) * 100)
        : calculateProgress(order),
      stages: rows.map((stage: any) => ({
        name: pickLocalized(stage.stage_name, stage.stage_name_ar),
        status: stage.status,
        team:
          pickLocalized(
            stage.assigned_work_center_name,
            stage.assigned_work_center_name_ar,
          ) || '—',
      })),
    }
  } catch (error) {
    // Keep the status-based estimate when stages have not been synced yet.
    console.error('Error fetching production order stages:', error)
  }
}

const clearFormError = (field: string) => {
  const next = { ...formErrors.value }
  delete next[field]
  formErrors.value = next
}

const openReschedulePopup = (order: ProductionOrder) => {
  currentOrder.value = order
  newStartTime.value = formatDateForInput(order.start_date)
  newEndTime.value = formatDateForInput(order.end_date)
  reason.value = 'Other'
  note.value = ''
  formErrors.value = {}
  showReschedulePopup.value = true
}

const validateReschedule = () => {
  const errors: Record<string, string> = {}
  if (!newStartTime.value) errors.start = t('productionSchedule.validation.startRequired')
  if (!newEndTime.value) errors.end = t('productionSchedule.validation.endRequired')
  if (!reason.value) errors.reason = t('productionSchedule.validation.reasonRequired')
  if (newStartTime.value && newEndTime.value && newEndTime.value <= newStartTime.value) {
    errors.end = t('productionSchedule.validation.endAfterStart')
  }
  return errors
}

const submitReschedule = async () => {
  if (!currentOrder.value || isLoading.value) return

  formErrors.value = validateReschedule()
  if (Object.keys(formErrors.value).length) {
    toast.error(
      t('productionSchedule.validation.checkFields'),
      t('productionSchedule.validation.incomplete'),
    )
    return
  }

  try {
    isLoading.value = true

    const orderId = currentOrder.value.id
    const payload = {
      production_order: orderId,
      new_start_time: new Date(newStartTime.value).toISOString(),
      new_end_time: new Date(newEndTime.value).toISOString(),
      reason_for_rescheduling: reason.value,
      notes: note.value,
    }

    // The rescheduling endpoint moves the order (and its open work orders) and
    // keeps the audit trail in one call.
    await axios.post(`${API_BASE_URL}rescheduling/`, payload)

    await fetchOrders()
    await fetchRescheduleRecords()

    showReschedulePopup.value = false
    // Use the stored values so the confirmation matches the list (timezone aware).
    const saved = orders.value.find((order) => order.id === orderId)
    toast.success(
      t('productionSchedule.rescheduledTitle'),
      t('productionSchedule.rescheduledMessage', {
        id: orderId,
        date: formatDateTime(saved?.end_date ?? payload.new_end_time),
      }),
    )
  } catch (error) {
    console.error('Error rescheduling order:', error)
    toast.error(
      t('productionSchedule.rescheduleFailed'),
      t('productionSchedule.nothingChanged'),
    )
  } finally {
    isLoading.value = false
  }
}

const fetchOrders = async () => {
  ordersLoading.value = true
  listError.value = ''
  try {
    const response = await axios.get(`${API_BASE_URL}production-orders/`)
    orders.value = response.data
  } catch (error) {
    console.error('Error fetching production orders:', error)
    listError.value = t('productionSchedule.loadFailed')
  } finally {
    ordersLoading.value = false
  }
}

const fetchProducts = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}products/`)
    products.value = response.data
  } catch (error) {
    console.error('Error fetching products:', error)
  }
}

const fetchProductionLines = async () => {
  try {
    const { data } = await axios.get(`${API_BASE_URL}production-lines/`)
    productionLines.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching production lines:', error)
  }
}

const fetchRescheduleRecords = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}rescheduling/`)
    rescheduleRecords.value = response.data
  } catch (error) {
    console.error('Error fetching reschedule records:', error)
  }
}

onMounted(() => {
  fetchOrders()
  fetchProducts()
  fetchProductionLines()
  fetchRescheduleRecords()
})
</script>
