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
          </li>
        </ul>
      </template>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { Boxes, Search } from '@lucide/vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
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

const { t } = useI18n()
const { number: formatNumber } = useFormatters()

const API = baseApiUrl

const summary = ref<Summary | null>(null)
const balances = ref<Balance[]>([])
const warehouses = ref<Warehouse[]>([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const warehouseFilter = ref<number | string>('')
const lowOnly = ref(false)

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

const loadAll = async () => {
  loading.value = true
  error.value = ''
  try {
    const [summaryResponse, balancesResponse, warehousesResponse] = await Promise.all([
      axios.get(`${API}/inventory/summary/`),
      axios.get(`${API}/inventory/stock-balances/`),
      axios.get(`${API}/inventory/warehouses/`),
    ])
    summary.value = summaryResponse.data
    balances.value = Array.isArray(balancesResponse.data) ? balancesResponse.data : []
    warehouses.value = Array.isArray(warehousesResponse.data) ? warehousesResponse.data : []
  } catch {
    error.value = t('inventory.stock.error')
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
</script>
