<template>
  <section class="space-y-4">
    <div class="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
      <div class="grid flex-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div class="relative">
          <label for="movement-search" class="sr-only">{{ t('actions.search') }}</label>
          <Search class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle" aria-hidden="true" />
          <input
            id="movement-search"
            v-model="search"
            type="search"
            :placeholder="t('actions.search')"
            :class="searchControlClasses"
          />
        </div>

        <select v-model="typeFilter" :class="controlClasses" :aria-label="t('inventory.filters.type')">
          <option value="">{{ t('inventory.filters.allTypes') }}</option>
          <option v-for="type in TYPES" :key="type" :value="type">
            {{ t(`inventory.movements.types.${type}`) }}
          </option>
        </select>

        <select v-model="warehouseFilter" :class="controlClasses" :aria-label="t('inventory.filters.warehouse')">
          <option value="">{{ t('inventory.filters.allWarehouses') }}</option>
          <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
            {{ pickLocalized(warehouse.name, warehouse.name_ar) }} · {{ warehouse.code }}
          </option>
        </select>

        <select v-model="orderFilter" :class="controlClasses" :aria-label="t('inventory.filters.order')">
          <option value="">{{ t('inventory.filters.allOrders') }}</option>
          <option v-for="order in orders" :key="order.id" :value="order.id">
            {{ order.order_number || order.order_name }}
          </option>
        </select>
      </div>

      <Button v-if="canRecord" class="w-full shrink-0 lg:w-auto" @click="openDialog">
        <template #icon><Plus class="size-4" aria-hidden="true" /></template>
        {{ t('inventory.movements.new') }}
      </Button>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-2">
      <p class="tabular text-xs text-fg-subtle" aria-live="polite">
        {{ t('inventory.movements.showing', { shown: movements.length, total }) }}
      </p>
      <Button v-if="hasFilters" variant="ghost" size="sm" @click="clearFilters">
        <template #icon><X class="size-4" aria-hidden="true" /></template>
        {{ t('inventory.filters.clear') }}
      </Button>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
      <button type="button" class="ms-2 font-semibold underline" @click="loadAll">
        {{ t('actions.retry') }}
      </button>
    </p>

    <div class="rounded-card border border-line bg-surface shadow-card">
      <p v-if="loading" class="px-4 py-6 text-sm text-fg-muted">{{ t('common.loading') }}</p>

      <EmptyState
        v-else-if="movements.length === 0"
        :icon="ArrowLeftRight"
        :title="hasFilters ? t('inventory.movements.emptyMatchTitle') : t('inventory.movements.emptyTitle')"
        :description="hasFilters ? t('inventory.movements.emptyMatchHint') : t('inventory.movements.emptyHint')"
      >
        <Button v-if="hasFilters" variant="secondary" size="sm" @click="clearFilters">
          {{ t('inventory.filters.clear') }}
        </Button>
        <Button v-else-if="canRecord" size="sm" @click="openDialog">
          {{ t('inventory.movements.new') }}
        </Button>
      </EmptyState>

      <template v-else>
        <div class="hidden overflow-x-auto lg:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.movements.columns.date') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.movements.columns.type') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.movements.columns.material') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.movements.columns.warehouse') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.movements.columns.quantity') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.movements.columns.order') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.movements.columns.user') }}</th>
                <th v-if="canDelete" scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.materials.columns.actions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="movement in movements" :key="movement.id" class="transition-colors hover:bg-surface-muted/60">
                <td class="whitespace-nowrap px-4 py-3 text-xs text-fg-muted">
                  {{ dateTime(movement.created_at) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="typeTone(movement.movement_type)">
                    {{ t(`inventory.movements.types.${movement.movement_type}`) }}
                  </Badge>
                </td>
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="movement.material_name" :ar="movement.material_name_ar" />
                  </p>
                  <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ movement.material_code }}</p>
                </td>
                <td class="px-3 py-3 text-fg-muted">
                  {{ pickLocalized(movement.warehouse_name, movement.warehouse_name_ar) }}
                  <span class="text-xs text-fg-subtle">· {{ movement.warehouse_code }}</span>
                </td>
                <td class="tabular px-3 py-3 text-end font-medium" :class="Number(movement.signed_quantity) < 0 ? 'text-danger' : 'text-success'">
                  {{ Number(movement.signed_quantity) > 0 ? '+' : '' }}{{ formatNumber(movement.signed_quantity, { maximumFractionDigits: 3 }) }}
                  <span class="text-xs text-fg-subtle">{{ movement.unit }}</span>
                </td>
                <td class="px-3 py-3 text-xs text-fg-muted">
                  <template v-if="movement.production_order">
                    <p class="font-medium text-fg">{{ movement.production_order_number }}</p>
                    <p v-if="movement.stage_name" class="mt-0.5 text-fg-subtle">{{ movement.stage_name }}</p>
                  </template>
                  <span v-else>—</span>
                </td>
                <td class="px-3 py-3 text-xs text-fg-muted">{{ movement.created_by_name || '—' }}</td>
                <td v-if="canDelete" class="px-3 py-3">
                  <div class="flex justify-end">
                    <IconButton
                      :label="t('actions.delete')"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="remove(movement)"
                    >
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="divide-y divide-line lg:hidden">
          <li v-for="movement in movements" :key="movement.id" class="space-y-2 px-4 py-3">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-medium text-fg">
                  <LocalizedText :en="movement.material_name" :ar="movement.material_name_ar" />
                </p>
                <p class="tabular mt-0.5 text-xs text-fg-subtle">
                  {{ movement.material_code }} · {{ movement.warehouse_code }} · {{ dateTime(movement.created_at) }}
                </p>
              </div>
              <Badge :tone="typeTone(movement.movement_type)">
                {{ t(`inventory.movements.types.${movement.movement_type}`) }}
              </Badge>
            </div>
            <div class="flex items-center justify-between gap-2">
              <p class="tabular text-sm font-semibold" :class="Number(movement.signed_quantity) < 0 ? 'text-danger' : 'text-success'">
                {{ Number(movement.signed_quantity) > 0 ? '+' : '' }}{{ formatNumber(movement.signed_quantity, { maximumFractionDigits: 3 }) }}
                {{ movement.unit }}
              </p>
              <Button v-if="canDelete" variant="danger" size="sm" @click="remove(movement)">{{ t('actions.delete') }}</Button>
            </div>
          </li>
        </ul>
      </template>

      <Pagination
        :page="page"
        :page-size="pageSize"
        :total="total"
        @update:page="setPage"
        @update:page-size="setPageSize"
      />
    </div>

    <Popup
      :title="t('inventory.movements.createTitle')"
      size="lg"
      :visible="showDialog"
      @update:visible="closeDialog"
    >
      <form id="movement-form" class="space-y-4" novalidate @submit.prevent="submit">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field :label="t('inventory.movements.fields.type')" html-for="movement-type" required>
            <select id="movement-type" v-model="form.movement_type" :class="controlClasses">
              <option v-for="type in TYPES" :key="type" :value="type">
                {{ t(`inventory.movements.types.${type}`) }}
              </option>
            </select>
          </Field>

          <Field :label="t('inventory.movements.fields.material')" html-for="movement-material" required :error="errors.material">
            <select id="movement-material" v-model="form.material" :class="controlClasses">
              <option value="">{{ t('actions.select') }}</option>
              <option v-for="material in materials" :key="material.id" :value="material.id">
                {{ material.code }} · {{ pickLocalized(material.name, material.name_ar) }}
              </option>
            </select>
          </Field>

          <Field :label="t('inventory.movements.fields.warehouse')" html-for="movement-warehouse" required :error="errors.warehouse">
            <select id="movement-warehouse" v-model="form.warehouse" :class="controlClasses">
              <option value="">{{ t('actions.select') }}</option>
              <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
                {{ warehouse.code }} · {{ pickLocalized(warehouse.name, warehouse.name_ar) }}
              </option>
            </select>
          </Field>

          <Field
            :label="t('inventory.movements.fields.quantity')"
            html-for="movement-quantity"
            required
            :hint="form.movement_type === 'adjustment' ? t('inventory.movements.hints.adjustment') : availableHint"
            :error="errors.quantity"
          >
            <input
              id="movement-quantity"
              v-model="form.quantity"
              type="number"
              inputmode="decimal"
              :min="form.movement_type === 'adjustment' ? undefined : '0.001'"
              step="0.001"
              :class="controlClasses"
              :aria-invalid="errors.quantity ? true : undefined"
              @input="clearError('quantity')"
            />
          </Field>

          <Field :label="t('inventory.movements.fields.unitCost')" html-for="movement-cost">
            <input id="movement-cost" v-model="form.unit_cost" type="number" inputmode="decimal" min="0" step="0.01" :class="controlClasses" />
          </Field>

          <Field :label="t('inventory.movements.fields.reference')" html-for="movement-reference">
            <input id="movement-reference" v-model="form.reference" type="text" maxlength="120" :class="controlClasses" />
          </Field>

          <Field
            :label="t('inventory.movements.fields.order')"
            html-for="movement-order"
            :hint="t('inventory.movements.hints.order')"
          >
            <select id="movement-order" v-model="form.production_order" :class="controlClasses">
              <option value="">{{ t('inventory.movements.noOrder') }}</option>
              <option v-for="order in orders" :key="order.id" :value="order.id">
                {{ order.order_number || order.order_name }}
              </option>
            </select>
          </Field>

          <Field
            :label="t('inventory.movements.fields.stage')"
            html-for="movement-stage"
            :hint="t('inventory.movements.hints.stage')"
          >
            <select id="movement-stage" v-model="form.stage_execution" :class="controlClasses" :disabled="!form.production_order">
              <option value="">{{ t('inventory.movements.noStage') }}</option>
              <option v-for="stage in stages" :key="stage.id" :value="stage.id">
                {{ stage.stage_name }}
              </option>
            </select>
          </Field>
        </div>

        <Field :label="t('inventory.movements.fields.notes')" html-for="movement-notes">
          <textarea id="movement-notes" v-model="form.notes" rows="2" :class="controlClasses" />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeDialog">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="movement-form" :loading="saving">
            {{ t('inventory.movements.new') }}
          </Button>
        </div>
      </template>
    </Popup>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { ArrowLeftRight, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import Pagination from '@/ui/Pagination.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { usePaginatedList } from '@/composables/usePaginatedList'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

type Tone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface Movement {
  id: number
  material: number
  material_name: string
  material_name_ar?: string
  material_code: string
  unit: string
  warehouse: number
  warehouse_name: string
  warehouse_name_ar?: string
  warehouse_code: string
  movement_type: string
  quantity: string
  signed_quantity: string
  production_order: number | null
  production_order_number?: string
  production_order_name?: string
  stage_execution: number | null
  stage_name?: string
  reference: string
  created_by_name?: string
  created_at: string
}

interface Material {
  id: number
  name: string
  name_ar?: string
  code: string
  unit: string
}

interface WarehouseRow {
  id: number
  name: string
  name_ar?: string
  code: string
}

interface Order {
  id: number
  order_number?: string
  order_name: string
}

interface Stage {
  id: number
  stage_name: string
}

interface MovementForm {
  movement_type: string
  material: number | string
  warehouse: number | string
  quantity: string
  unit_cost: string
  production_order: number | string
  stage_execution: number | string
  reference: string
  notes: string
}

const TYPES = ['receipt', 'issue', 'return', 'adjustment'] as const

const { t } = useI18n()
const { number: formatNumber, dateTime } = useFormatters()
const userStore = useUserStore()

const API = baseApiUrl
const MOVEMENTS_URL = `${API}/inventory/stock-movements/`

const roleKey = computed(() => {
  const raw = userStore.user?.role_key ?? userStore.user?.role ?? ''
  return raw.toLowerCase().replace(/\s+/g, '_')
})

const canRecord = computed(() =>
  ['admin', 'production_manager', 'production_planner', 'supervisor', 'operator'].includes(
    roleKey.value,
  ),
)
const canDelete = computed(() =>
  ['admin', 'production_manager', 'supervisor'].includes(roleKey.value),
)

const materials = ref<Material[]>([])
const warehouses = ref<WarehouseRow[]>([])
const orders = ref<Order[]>([])
const stages = ref<Stage[]>([])
const metaFailed = ref(false)
const search = ref('')
const typeFilter = ref('')
const warehouseFilter = ref<number | string>('')
const orderFilter = ref<number | string>('')

const {
  items: movements,
  total,
  page,
  pageSize,
  loading,
  failed,
  load,
  reload,
  setPage,
  setPageSize,
} = usePaginatedList<Movement>(MOVEMENTS_URL, () => ({
  search: search.value.trim() || undefined,
  movement_type: typeFilter.value || undefined,
  warehouse: warehouseFilter.value || undefined,
  production_order: orderFilter.value || undefined,
}))

const error = computed(() => {
  if (metaFailed.value) return t('inventory.movements.loadFailed')
  return failed.value ? t('inventory.movements.loadFailed') : ''
})

const showDialog = ref(false)
const saving = ref(false)
const errors = ref<Record<string, string>>({})
const available = ref<string | null>(null)

const emptyForm = (): MovementForm => ({
  movement_type: 'receipt',
  material: '',
  warehouse: '',
  quantity: '',
  unit_cost: '',
  production_order: '',
  stage_execution: '',
  reference: '',
  notes: '',
})

const form = reactive<MovementForm>(emptyForm())

const hasFilters = computed(
  () =>
    search.value.trim() !== '' ||
    typeFilter.value !== '' ||
    warehouseFilter.value !== '' ||
    orderFilter.value !== '',
)

const typeTone = (type: string): Tone => {
  switch (type) {
    case 'receipt':
      return 'success'
    case 'issue':
      return 'warning'
    case 'return':
      return 'info'
    default:
      return 'neutral'
  }
}

const availableHint = computed(() => {
  if (available.value === null) return ''
  const material = materials.value.find((row) => row.id === Number(form.material))
  return t('inventory.movements.available', {
    value: formatNumber(available.value, { maximumFractionDigits: 3 }),
    unit: material?.unit ?? '',
  })
})

const clearFilters = () => {
  search.value = ''
  typeFilter.value = ''
  warehouseFilter.value = ''
  orderFilter.value = ''
}

const loadMeta = async () => {
  metaFailed.value = false
  try {
    const [materialsResponse, warehousesResponse, ordersResponse] =
      await Promise.all([
        axios.get(`${API}/inventory/materials/`),
        axios.get(`${API}/inventory/warehouses/`),
        axios.get(`${API}/production-orders/`),
      ])
    materials.value = Array.isArray(materialsResponse.data) ? materialsResponse.data : []
    warehouses.value = Array.isArray(warehousesResponse.data) ? warehousesResponse.data : []
    orders.value = Array.isArray(ordersResponse.data) ? ordersResponse.data : []
  } catch {
    metaFailed.value = true
  }
}

const loadAll = async () => {
  await Promise.all([loadMeta(), reload()])
}

const loadAvailability = async () => {
  if (!form.material || !form.warehouse) {
    available.value = null
    return
  }
  try {
    const { data } = await axios.get(`${API}/inventory/stock-balances/`, {
      params: { material: form.material, warehouse: form.warehouse },
    })
    const row = Array.isArray(data) ? data[0] : null
    available.value = row ? row.quantity : '0'
  } catch {
    available.value = null
  }
}

const loadStages = async () => {
  stages.value = []
  form.stage_execution = ''
  if (!form.production_order) return
  try {
    const { data } = await axios.get(`${API}/production-order-stages/`, {
      params: { production_order: form.production_order },
    })
    stages.value = Array.isArray(data) ? data : []
  } catch {
    stages.value = []
  }
}

watch([() => form.material, () => form.warehouse], loadAvailability)
watch(() => form.production_order, loadStages)

const clearError = (field: string) => {
  delete errors.value[field]
}

const openDialog = () => {
  errors.value = {}
  available.value = null
  Object.assign(form, emptyForm())
  stages.value = []
  showDialog.value = true
}

const closeDialog = () => {
  showDialog.value = false
  errors.value = {}
}

const validate = () => {
  const next: Record<string, string> = {}
  if (!form.material) next.material = t('validation.selectOne')
  if (!form.warehouse) next.warehouse = t('validation.selectOne')
  const quantity = Number(form.quantity)
  if (form.quantity === '' || Number.isNaN(quantity) || quantity === 0) {
    next.quantity = t('validation.number')
  } else if (form.movement_type !== 'adjustment' && quantity < 0) {
    next.quantity = t('validation.positive')
  }
  return next
}

const applyApiErrors = (data: unknown) => {
  if (!data || typeof data !== 'object') return
  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    errors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const submit = async () => {
  if (saving.value) return
  errors.value = validate()
  if (Object.keys(errors.value).length) {
    toast.error(t('validation.fixErrors'))
    return
  }

  saving.value = true
  const payload: Record<string, unknown> = {
    material: Number(form.material),
    warehouse: Number(form.warehouse),
    movement_type: form.movement_type,
    quantity: form.quantity,
    reference: form.reference.trim(),
    notes: form.notes.trim(),
  }
  if (form.unit_cost !== '') payload.unit_cost = form.unit_cost
  if (form.production_order) payload.production_order = Number(form.production_order)
  if (form.stage_execution) payload.stage_execution = Number(form.stage_execution)

  try {
    await axios.post(MOVEMENTS_URL, payload)
    toast.success(t('inventory.movements.created'))
    showDialog.value = false
    await reload()
  } catch (value) {
    applyApiErrors((value as { response?: { data?: unknown } })?.response?.data)
    toast.error(t('inventory.movements.saveFailed'))
  } finally {
    saving.value = false
  }
}

const remove = async (movement: Movement) => {
  const confirmed = await confirmAction({
    title: t('inventory.movements.deleteTitle'),
    message: t('inventory.movements.deleteMessage'),
    confirmLabel: t('actions.delete'),
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${MOVEMENTS_URL}${movement.id}/`)
    toast.success(t('inventory.movements.deleted'))
    await load()
  } catch {
    toast.error(t('inventory.movements.deleteFailed'))
  }
}

onMounted(loadAll)
</script>
