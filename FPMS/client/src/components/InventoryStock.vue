<template>
  <section class="space-y-4">
    <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('inventory.summary.stockValue') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold text-fg">
          {{ formatNumber(summary?.stock_value ?? 0, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('inventory.summary.materials') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold text-fg">
          {{ formatNumber(summary?.materials ?? 0) }}
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('inventory.summary.lowStock') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold" :class="summary?.low_stock_count ? 'text-danger' : 'text-fg'">
          {{ formatNumber(summary?.low_stock_count ?? 0) }}
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('inventory.summary.openShortages') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold" :class="summary?.open_requirements ? 'text-warning' : 'text-fg'">
          {{ formatNumber(summary?.open_requirements ?? 0) }}
        </p>
        <p v-if="summary?.open_requirements" class="tabular mt-1 text-xs text-fg-subtle">
          {{ t('inventory.summary.shortageUnits', { value: formatNumber(summary.shortage_units) }) }}
        </p>
      </article>
    </div>

    <div class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_auto] xl:items-end">
        <div class="relative">
          <label for="stock-search" class="sr-only">{{ t('inventory.stock.search') }}</label>
          <Search class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle" aria-hidden="true" />
          <input
            id="stock-search"
            v-model="search"
            type="search"
            :placeholder="t('inventory.stock.search')"
            :class="searchControlClasses"
          />
        </div>

        <Field :label="t('inventory.filters.warehouse')" html-for="stock-warehouse">
          <select id="stock-warehouse" v-model="warehouseFilter" :class="controlClasses">
            <option value="">{{ t('inventory.filters.allWarehouses') }}</option>
            <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
              {{ pickLocalized(warehouse.name, warehouse.name_ar) }} · {{ warehouse.code }}
            </option>
          </select>
        </Field>

        <div class="flex flex-wrap items-center gap-3">
          <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-fg-muted">
            <input v-model="lowOnly" type="checkbox" class="size-4 rounded border-line accent-accent" />
            {{ t('inventory.filters.lowStockOnly') }}
          </label>
          <Button v-if="canManage" variant="secondary" @click="openTransfer">
            <template #icon><ArrowLeftRight class="size-4" aria-hidden="true" /></template>
            {{ t('inventory.transfer.action') }}
          </Button>
          <Button variant="secondary" :loading="loading" @click="loadAll">
            {{ t('actions.refresh') }}
          </Button>
        </div>
      </div>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
      <button type="button" class="ms-2 font-semibold underline" @click="loadAll">
        {{ t('inventory.stock.retry') }}
      </button>
    </p>

    <div class="rounded-card border border-line bg-surface shadow-card">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3">
        <p class="text-sm font-semibold text-fg">{{ t('inventory.tabs.stock') }}</p>
        <p class="tabular text-xs text-fg-subtle" aria-live="polite">
          {{ t('inventory.stock.showing', { shown: filteredBalances.length, total: balances.length }) }}
        </p>
      </div>

      <p v-if="loading" class="px-4 py-6 text-sm text-fg-muted">{{ t('inventory.stock.loading') }}</p>

      <EmptyState
        v-else-if="filteredBalances.length === 0"
        :icon="Boxes"
        :title="hasFilters ? t('inventory.stock.emptyMatchTitle') : t('inventory.stock.emptyTitle')"
        :description="hasFilters ? t('inventory.stock.emptyMatchHint') : t('inventory.stock.emptyHint')"
      >
        <Button v-if="hasFilters" variant="secondary" size="sm" @click="clearFilters">
          {{ t('inventory.filters.clear') }}
        </Button>
      </EmptyState>

      <template v-else>
        <div class="hidden overflow-x-auto sm:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.stock.columns.material') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.stock.columns.warehouse') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.stock.columns.onHand') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.stock.columns.reorder') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.stock.columns.value') }}</th>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.stock.columns.status') }}</th>
                <th v-if="canManage" scope="col" class="px-4 py-2.5 text-end font-semibold">{{ t('inventory.materials.columns.actions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="balance in filteredBalances" :key="balance.id" class="transition-colors hover:bg-surface-muted/60">
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="balance.material_name" :ar="balance.material_name_ar" />
                  </p>
                  <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ balance.material_code }}</p>
                </td>
                <td class="px-3 py-3 text-fg-muted">
                  {{ pickLocalized(balance.warehouse_name, balance.warehouse_name_ar) }}
                  <span class="text-xs text-fg-subtle">· {{ balance.warehouse_code }}</span>
                </td>
                <td class="tabular px-3 py-3 text-end font-medium text-fg">
                  {{ formatNumber(balance.quantity, { maximumFractionDigits: 3 }) }}
                  <span class="text-xs text-fg-subtle">{{ balance.unit }}</span>
                </td>
                <td class="tabular px-3 py-3 text-end text-fg-muted">
                  {{ formatNumber(balance.reorder_point, { maximumFractionDigits: 3 }) }}
                </td>
                <td class="tabular px-3 py-3 text-end text-fg-muted">
                  {{ formatNumber(balance.value, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}
                </td>
                <td class="px-4 py-3">
                  <Badge :tone="isLow(balance) ? 'danger' : 'success'" dot>
                    {{ isLow(balance) ? t('inventory.stock.status.low') : t('inventory.stock.status.ok') }}
                  </Badge>
                </td>
                <td v-if="canManage" class="px-4 py-3">
                  <div class="flex justify-end">
                    <Button variant="secondary" size="sm" @click="openStocktake(balance)">
                      {{ t('inventory.stocktake.action') }}
                    </Button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="divide-y divide-line sm:hidden">
          <li v-for="balance in filteredBalances" :key="balance.id" class="space-y-2 px-4 py-3">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-medium text-fg">
                  <LocalizedText :en="balance.material_name" :ar="balance.material_name_ar" />
                </p>
                <p class="tabular mt-0.5 text-xs text-fg-subtle">
                  {{ balance.material_code }} · {{ balance.warehouse_code }}
                </p>
              </div>
              <Badge :tone="isLow(balance) ? 'danger' : 'success'" dot>
                {{ isLow(balance) ? t('inventory.stock.status.low') : t('inventory.stock.status.ok') }}
              </Badge>
            </div>
            <dl class="grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.stock.columns.onHand') }}</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">
                  {{ formatNumber(balance.quantity, { maximumFractionDigits: 3 }) }} {{ balance.unit }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.stock.columns.reorder') }}</dt>
                <dd class="tabular mt-0.5 text-fg-muted">
                  {{ formatNumber(balance.reorder_point, { maximumFractionDigits: 3 }) }}
                </dd>
              </div>
            </dl>
            <Button v-if="canManage" variant="secondary" size="sm" class="w-full" @click="openStocktake(balance)">
              {{ t('inventory.stocktake.action') }}
            </Button>
          </li>
        </ul>
      </template>
    </div>

    <Popup
      :title="t('inventory.transfer.title')"
      size="md"
      :visible="showTransfer"
      @update:visible="closeTransfer"
    >
      <form id="transfer-form" class="space-y-4" novalidate @submit.prevent="submitTransfer">
        <Field
          :label="t('inventory.transfer.fields.material')"
          html-for="transfer-material"
          required
          :error="transferErrors.material"
        >
          <select id="transfer-material" v-model="transferForm.material" :class="controlClasses">
            <option value="">{{ t('actions.select') }}</option>
            <option v-for="material in materials" :key="material.id" :value="material.id">
              {{ material.code }} · {{ pickLocalized(material.name, material.name_ar) }}
            </option>
          </select>
        </Field>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('inventory.transfer.fields.from')"
            html-for="transfer-from"
            required
            :error="transferErrors.from_warehouse"
          >
            <select id="transfer-from" v-model="transferForm.from_warehouse" :class="controlClasses">
              <option value="">{{ t('actions.select') }}</option>
              <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
                {{ warehouse.code }} · {{ pickLocalized(warehouse.name, warehouse.name_ar) }}
              </option>
            </select>
          </Field>
          <Field
            :label="t('inventory.transfer.fields.to')"
            html-for="transfer-to"
            required
            :error="transferErrors.to_warehouse"
          >
            <select id="transfer-to" v-model="transferForm.to_warehouse" :class="controlClasses">
              <option value="">{{ t('actions.select') }}</option>
              <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
                {{ warehouse.code }} · {{ pickLocalized(warehouse.name, warehouse.name_ar) }}
              </option>
            </select>
          </Field>
        </div>

        <Field
          :label="t('inventory.transfer.fields.quantity')"
          html-for="transfer-quantity"
          required
          :hint="transferAvailableHint"
          :error="transferErrors.quantity"
        >
          <input
            id="transfer-quantity"
            v-model="transferForm.quantity"
            type="number"
            inputmode="decimal"
            min="0.001"
            step="0.001"
            :class="controlClasses"
            :aria-invalid="transferErrors.quantity ? true : undefined"
          />
        </Field>

        <Field :label="t('inventory.transfer.fields.reference')" html-for="transfer-reference">
          <input id="transfer-reference" v-model="transferForm.reference" type="text" maxlength="120" :class="controlClasses" />
        </Field>

        <Field :label="t('inventory.transfer.fields.notes')" html-for="transfer-notes">
          <textarea id="transfer-notes" v-model="transferForm.notes" rows="2" :class="controlClasses" />
        </Field>

        <p v-if="transferErrors.detail" class="rounded-control border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">
          {{ transferErrors.detail }}
        </p>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="transferSaving" @click="closeTransfer">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="transfer-form" :loading="transferSaving">
            {{ t('inventory.transfer.submit') }}
          </Button>
        </div>
      </template>
    </Popup>

    <Popup
      :title="t('inventory.stocktake.title')"
      size="md"
      :visible="showStocktake"
      @update:visible="closeStocktake"
    >
      <form v-if="stocktakeBalance" id="stocktake-form" class="space-y-4" novalidate @submit.prevent="submitStocktake">
        <div class="rounded-card border border-line bg-surface-muted/50 p-3 text-sm">
          <p class="font-medium text-fg">
            <LocalizedText :en="stocktakeBalance.material_name" :ar="stocktakeBalance.material_name_ar" />
          </p>
          <p class="tabular mt-1 text-xs text-fg-subtle">
            {{ stocktakeBalance.material_code }} · {{ stocktakeBalance.warehouse_code }} ·
            {{ t('inventory.stocktake.systemQuantity', {
              value: formatNumber(stocktakeBalance.quantity, { maximumFractionDigits: 3 }),
              unit: stocktakeBalance.unit,
            }) }}
          </p>
        </div>

        <Field
          :label="t('inventory.stocktake.fields.counted')"
          html-for="stocktake-counted"
          required
          :hint="t('inventory.stocktake.hint')"
          :error="stocktakeErrors.counted_quantity"
        >
          <input
            id="stocktake-counted"
            v-model="stocktakeForm.counted"
            type="number"
            inputmode="decimal"
            min="0"
            step="0.001"
            :class="controlClasses"
            :aria-invalid="stocktakeErrors.counted_quantity ? true : undefined"
          />
        </Field>

        <div class="flex items-center justify-between rounded-card border border-line bg-surface-muted/40 px-3 py-2 text-sm">
          <span class="text-fg-muted">{{ t('inventory.stocktake.difference') }}</span>
          <span class="tabular font-semibold" :class="stocktakeDifference === 0 ? 'text-fg' : stocktakeDifference > 0 ? 'text-success' : 'text-danger'">
            {{ stocktakeDifference > 0 ? '+' : '' }}{{ formatNumber(stocktakeDifference, { maximumFractionDigits: 3 }) }}
            {{ stocktakeBalance.unit }}
          </span>
        </div>

        <Field :label="t('inventory.stocktake.fields.notes')" html-for="stocktake-notes">
          <textarea id="stocktake-notes" v-model="stocktakeForm.notes" rows="2" :class="controlClasses" />
        </Field>

        <p v-if="stocktakeErrors.detail" class="rounded-control border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">
          {{ stocktakeErrors.detail }}
        </p>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="stocktakeSaving" @click="closeStocktake">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="stocktake-form" :loading="stocktakeSaving">
            {{ t('inventory.stocktake.submit') }}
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
import { ArrowLeftRight, Boxes, Search } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { toast } from '@/composables/useToast'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

interface Summary {
  materials: number
  warehouses: number
  stock_value: string
  low_stock_count: number
  open_requirements: number
  shortage_units: string
}

interface Balance {
  id: number
  material: number
  material_name: string
  material_name_ar?: string
  material_code: string
  unit: string
  reorder_point: string
  warehouse: number
  warehouse_name: string
  warehouse_name_ar?: string
  warehouse_code: string
  quantity: string
  value: string
  is_low_stock: boolean
}

interface Warehouse {
  id: number
  name: string
  name_ar?: string
  code: string
}

interface Material {
  id: number
  name: string
  name_ar?: string
  code: string
  unit: string
}

const { t } = useI18n()
const { number: formatNumber } = useFormatters()
const userStore = useUserStore()

const API = baseApiUrl

const roleKey = computed(() => {
  const raw = userStore.user?.role_key ?? userStore.user?.role ?? ''
  return raw.toLowerCase().replace(/\s+/g, '_')
})
const canManage = computed(() =>
  ['admin', 'production_manager', 'production_planner', 'supervisor'].includes(roleKey.value),
)

const summary = ref<Summary | null>(null)
const balances = ref<Balance[]>([])
const warehouses = ref<Warehouse[]>([])
const materials = ref<Material[]>([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const warehouseFilter = ref<number | string>('')
const lowOnly = ref(false)

const showTransfer = ref(false)
const transferSaving = ref(false)
const transferErrors = ref<Record<string, string>>({})
const transferForm = reactive({
  material: '' as number | string,
  from_warehouse: '' as number | string,
  to_warehouse: '' as number | string,
  quantity: '',
  reference: '',
  notes: '',
})
const transferAvailable = ref<string | null>(null)

const showStocktake = ref(false)
const stocktakeBalance = ref<Balance | null>(null)
const stocktakeSaving = ref(false)
const stocktakeErrors = ref<Record<string, string>>({})
const stocktakeForm = reactive({ counted: '', notes: '' })

const hasFilters = computed(
  () => search.value.trim() !== '' || warehouseFilter.value !== '' || lowOnly.value,
)

const isLow = (balance: Balance) => balance.is_low_stock

const filteredBalances = computed(() => {
  const query = search.value.trim().toLowerCase()
  return balances.value.filter((balance) => {
    if (warehouseFilter.value && balance.warehouse !== Number(warehouseFilter.value)) return false
    if (lowOnly.value && !isLow(balance)) return false
    if (!query) return true
    return [
      balance.material_name,
      balance.material_name_ar,
      balance.material_code,
      balance.warehouse_name,
      balance.warehouse_name_ar,
      balance.warehouse_code,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
  })
})

const clearFilters = () => {
  search.value = ''
  warehouseFilter.value = ''
  lowOnly.value = false
}

const transferAvailableHint = computed(() => {
  if (transferAvailable.value === null) return ''
  const material = materials.value.find((row) => row.id === Number(transferForm.material))
  return t('inventory.movements.available', {
    value: formatNumber(transferAvailable.value, { maximumFractionDigits: 3 }),
    unit: material?.unit ?? '',
  })
})

const stocktakeDifference = computed(() => {
  if (!stocktakeBalance.value || stocktakeForm.counted === '') return 0
  const counted = Number(stocktakeForm.counted)
  if (Number.isNaN(counted)) return 0
  return Math.round((counted - Number(stocktakeBalance.value.quantity)) * 1000) / 1000
})

const loadTransferAvailability = async () => {
  if (!transferForm.material || !transferForm.from_warehouse) {
    transferAvailable.value = null
    return
  }
  try {
    const { data } = await axios.get(`${API}/inventory/stock-balances/`, {
      params: {
        material: transferForm.material,
        warehouse: transferForm.from_warehouse,
      },
    })
    const row = Array.isArray(data) ? data[0] : null
    transferAvailable.value = row ? row.quantity : '0'
  } catch {
    transferAvailable.value = null
  }
}

watch(
  [() => transferForm.material, () => transferForm.from_warehouse],
  loadTransferAvailability,
)

const openTransfer = () => {
  transferErrors.value = {}
  transferAvailable.value = null
  Object.assign(transferForm, {
    material: '',
    from_warehouse: warehouseFilter.value || warehouses.value[0]?.id || '',
    to_warehouse: '',
    quantity: '',
    reference: '',
    notes: '',
  })
  showTransfer.value = true
}

const closeTransfer = () => {
  showTransfer.value = false
  transferErrors.value = {}
}

const applyErrors = (target: Record<string, string>, data: unknown) => {
  if (!data || typeof data !== 'object') return
  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    target[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const submitTransfer = async () => {
  if (transferSaving.value) return
  const next: Record<string, string> = {}
  if (!transferForm.material) next.material = t('validation.selectOne')
  if (!transferForm.from_warehouse) next.from_warehouse = t('validation.selectOne')
  if (!transferForm.to_warehouse) next.to_warehouse = t('validation.selectOne')
  const quantity = Number(transferForm.quantity)
  if (!transferForm.quantity || Number.isNaN(quantity) || quantity <= 0) {
    next.quantity = t('validation.positive')
  }
  transferErrors.value = next
  if (Object.keys(next).length) {
    toast.error(t('validation.fixErrors'))
    return
  }

  transferSaving.value = true
  try {
    await axios.post(`${API}/inventory/transfers/`, {
      material: Number(transferForm.material),
      from_warehouse: Number(transferForm.from_warehouse),
      to_warehouse: Number(transferForm.to_warehouse),
      quantity: transferForm.quantity,
      reference: transferForm.reference.trim(),
      notes: transferForm.notes.trim(),
    })
    toast.success(t('inventory.transfer.done'))
    showTransfer.value = false
    await loadAll()
  } catch (value) {
    applyErrors(
      transferErrors.value,
      (value as { response?: { data?: unknown } })?.response?.data,
    )
    toast.error(t('inventory.transfer.failed'))
  } finally {
    transferSaving.value = false
  }
}

const openStocktake = (balance: Balance) => {
  stocktakeErrors.value = {}
  stocktakeBalance.value = balance
  Object.assign(stocktakeForm, { counted: balance.quantity, notes: '' })
  showStocktake.value = true
}

const closeStocktake = () => {
  showStocktake.value = false
  stocktakeBalance.value = null
  stocktakeErrors.value = {}
}

const submitStocktake = async () => {
  const balance = stocktakeBalance.value
  if (!balance || stocktakeSaving.value) return
  const next: Record<string, string> = {}
  const counted = Number(stocktakeForm.counted)
  if (stocktakeForm.counted === '' || Number.isNaN(counted) || counted < 0) {
    next.counted_quantity = t('validation.number')
  }
  stocktakeErrors.value = next
  if (Object.keys(next).length) {
    toast.error(t('validation.fixErrors'))
    return
  }

  stocktakeSaving.value = true
  try {
    await axios.post(`${API}/inventory/stocktakes/`, {
      material: balance.material,
      warehouse: balance.warehouse,
      counted_quantity: stocktakeForm.counted,
      notes: stocktakeForm.notes.trim(),
    })
    toast.success(t('inventory.stocktake.done'), balance.material_code)
    showStocktake.value = false
    stocktakeBalance.value = null
    await loadAll()
  } catch (value) {
    applyErrors(
      stocktakeErrors.value,
      (value as { response?: { data?: unknown } })?.response?.data,
    )
    toast.error(t('inventory.stocktake.failed'))
  } finally {
    stocktakeSaving.value = false
  }
}

const loadAll = async () => {
  loading.value = true
  error.value = ''
  try {
    const [summaryResponse, balancesResponse, warehousesResponse, materialsResponse] = await Promise.all([
      axios.get(`${API}/inventory/summary/`),
      axios.get(`${API}/inventory/stock-balances/`),
      axios.get(`${API}/inventory/warehouses/`),
      axios.get(`${API}/inventory/materials/`),
    ])
    summary.value = summaryResponse.data
    balances.value = Array.isArray(balancesResponse.data) ? balancesResponse.data : []
    warehouses.value = Array.isArray(warehousesResponse.data) ? warehousesResponse.data : []
    materials.value = Array.isArray(materialsResponse.data)
      ? materialsResponse.data
      : (materialsResponse.data?.results ?? [])
  } catch {
    error.value = t('inventory.stock.error')
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
</script>
