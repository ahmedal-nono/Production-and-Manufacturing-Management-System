<template>
  <section class="space-y-4">
    <div class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
      <div class="grid gap-3 sm:grid-cols-[minmax(0,2fr)_auto] sm:items-end">
        <Field :label="t('inventory.requirements.orderLabel')" html-for="requirement-order">
          <select id="requirement-order" v-model="selectedOrder" :class="controlClasses">
            <option value="">{{ t('inventory.requirements.selectOrder') }}</option>
            <option v-for="order in orders" :key="order.id" :value="order.id">
              {{ order.order_number || order.order_name }} · {{ order.order_name }}
            </option>
          </select>
        </Field>

        <div class="flex flex-wrap gap-2">
          <Button
            v-if="canManage && selectedOrder"
            variant="secondary"
            :loading="generating"
            @click="generate"
          >
            {{ t('inventory.requirements.generate') }}
          </Button>
          <Button v-if="selectedOrder" variant="secondary" :loading="loading" @click="loadRequirements">
            {{ t('actions.refresh') }}
          </Button>
        </div>
      </div>
      <p v-if="canManage && selectedOrder" class="mt-3 text-xs text-fg-subtle">
        {{ t('inventory.requirements.generateHint') }}
      </p>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
    </p>

    <EmptyState
      v-if="!selectedOrder"
      :icon="ClipboardList"
      :title="t('inventory.requirements.noOrderTitle')"
      :description="t('inventory.requirements.noOrderHint')"
    />

    <div v-else class="rounded-card border border-line bg-surface shadow-card">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3">
        <p class="text-sm font-semibold text-fg">{{ t('inventory.requirements.orderLabel') }}</p>
        <p class="tabular text-xs text-fg-subtle" aria-live="polite">
          {{ t('inventory.requirements.showing', { shown: requirements.length, total: requirements.length }) }}
        </p>
      </div>

      <p v-if="loading" class="px-4 py-6 text-sm text-fg-muted">{{ t('common.loading') }}</p>

      <EmptyState
        v-else-if="requirements.length === 0"
        :icon="ClipboardList"
        :title="t('inventory.requirements.emptyTitle')"
        :description="t('inventory.requirements.emptyHint')"
      >
        <Button v-if="canManage" size="sm" :loading="generating" @click="generate">
          {{ t('inventory.requirements.generate') }}
        </Button>
      </EmptyState>

      <template v-else>
        <div class="hidden overflow-x-auto md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.requirements.columns.material') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.requirements.columns.required') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.requirements.columns.issued') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.requirements.columns.remaining') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.requirements.columns.progress') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.requirements.columns.status') }}</th>
                <th v-if="canManage" scope="col" class="px-4 py-2.5 text-end font-semibold">
                  {{ t('inventory.materials.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="row in requirements" :key="row.id" class="transition-colors hover:bg-surface-muted/60">
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="row.material_name" :ar="row.material_name_ar" />
                  </p>
                  <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ row.material_code }} · {{ row.unit }}</p>
                </td>
                <td class="tabular px-3 py-3 text-end text-fg">{{ formatNumber(row.required_quantity, { maximumFractionDigits: 3 }) }}</td>
                <td class="tabular px-3 py-3 text-end text-fg-muted">{{ formatNumber(row.issued_quantity, { maximumFractionDigits: 3 }) }}</td>
                <td class="tabular px-3 py-3 text-end" :class="Number(row.remaining_quantity) > 0 ? 'text-warning' : 'text-fg-muted'">
                  {{ formatNumber(row.remaining_quantity, { maximumFractionDigits: 3 }) }}
                </td>
                <td class="px-3 py-3">
                  <div class="flex items-center gap-2">
                    <div class="h-2 w-24 overflow-hidden rounded-full bg-surface-muted">
                      <div
                        class="h-full rounded-full transition-[width]"
                        :class="row.is_complete ? 'bg-success' : 'bg-accent'"
                        :style="{ width: `${row.progress_percent}%` }"
                      />
                    </div>
                    <span class="tabular text-xs text-fg-muted">{{ formatNumber(row.progress_percent) }}%</span>
                  </div>
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="row.is_complete ? 'success' : 'warning'" dot>
                    {{ row.is_complete ? t('inventory.requirements.status.complete') : t('inventory.requirements.status.open') }}
                  </Badge>
                </td>
                <td v-if="canManage" class="px-4 py-3">
                  <div class="flex flex-wrap justify-end gap-2">
                    <Button size="sm" :disabled="row.is_complete" @click="openIssue(row)">
                      {{ t('inventory.requirements.issue') }}
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      :disabled="Number(row.issued_quantity) <= 0"
                      @click="openReturn(row)"
                    >
                      {{ t('inventory.requirements.return') }}
                    </Button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="divide-y divide-line md:hidden">
          <li v-for="row in requirements" :key="row.id" class="space-y-2 px-4 py-3">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-medium text-fg">
                  <LocalizedText :en="row.material_name" :ar="row.material_name_ar" />
                </p>
                <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ row.material_code }} · {{ row.unit }}</p>
              </div>
              <Badge :tone="row.is_complete ? 'success' : 'warning'" dot>
                {{ row.is_complete ? t('inventory.requirements.status.complete') : t('inventory.requirements.status.open') }}
              </Badge>
            </div>
            <dl class="grid grid-cols-3 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.requirements.columns.required') }}</dt>
                <dd class="tabular mt-0.5 text-fg">{{ formatNumber(row.required_quantity, { maximumFractionDigits: 3 }) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.requirements.columns.issued') }}</dt>
                <dd class="tabular mt-0.5 text-fg-muted">{{ formatNumber(row.issued_quantity, { maximumFractionDigits: 3 }) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.requirements.columns.remaining') }}</dt>
                <dd class="tabular mt-0.5 text-warning">{{ formatNumber(row.remaining_quantity, { maximumFractionDigits: 3 }) }}</dd>
              </div>
            </dl>
            <div class="flex flex-wrap gap-2">
              <Button v-if="canManage" size="sm" class="flex-1" :disabled="row.is_complete" @click="openIssue(row)">
                {{ t('inventory.requirements.issue') }}
              </Button>
              <Button
                v-if="canManage"
                variant="secondary"
                size="sm"
                class="flex-1"
                :disabled="Number(row.issued_quantity) <= 0"
                @click="openReturn(row)"
              >
                {{ t('inventory.requirements.return') }}
              </Button>
            </div>
          </li>
        </ul>
      </template>
    </div>

    <Popup
      :title="mode === 'return' ? t('inventory.requirements.returnTitle') : t('inventory.requirements.issueTitle')"
      size="md"
      :visible="showIssue"
      @update:visible="closeIssue"
    >
      <form v-if="activeRequirement" id="issue-form" class="space-y-4" novalidate @submit.prevent="submitIssue">
        <div class="rounded-card border border-line bg-surface-muted/50 p-3 text-sm">
          <p class="font-medium text-fg">
            <LocalizedText :en="activeRequirement.material_name" :ar="activeRequirement.material_name_ar" />
          </p>
          <p class="tabular mt-1 text-xs text-fg-subtle">
            {{ activeRequirement.material_code }} ·
            <template v-if="mode === 'return'">
              {{ t('inventory.requirements.issuedUnits', {
                value: formatNumber(activeRequirement.issued_quantity, { maximumFractionDigits: 3 }),
                unit: activeRequirement.unit,
              }) }}
            </template>
            <template v-else>
              {{ t('inventory.requirements.columns.remaining') }}:
              {{ formatNumber(activeRequirement.remaining_quantity, { maximumFractionDigits: 3 }) }}
              {{ activeRequirement.unit }}
            </template>
          </p>
        </div>

        <Field :label="t('inventory.requirements.issueFields.warehouse')" html-for="issue-warehouse" required :error="errors.warehouse">
          <select id="issue-warehouse" v-model="issueForm.warehouse" :class="controlClasses">
            <option value="">{{ t('actions.select') }}</option>
            <option v-for="warehouse in warehouses" :key="warehouse.id" :value="warehouse.id">
              {{ warehouse.code }} · {{ pickLocalized(warehouse.name, warehouse.name_ar) }}
            </option>
          </select>
        </Field>

        <Field
          :label="t('inventory.requirements.issueFields.quantity')"
          html-for="issue-quantity"
          required
          :hint="mode === 'return' ? returnHint : issueAvailableHint"
          :error="errors.quantity"
        >
          <input
            id="issue-quantity"
            v-model="issueForm.quantity"
            type="number"
            inputmode="decimal"
            min="0.001"
            step="0.001"
            :class="controlClasses"
            :aria-invalid="errors.quantity ? true : undefined"
            @input="clearError('quantity')"
          />
        </Field>

        <Field :label="t('inventory.requirements.issueFields.stage')" html-for="issue-stage">
          <select id="issue-stage" v-model="issueForm.stage_execution" :class="controlClasses">
            <option value="">{{ t('inventory.movements.noStage') }}</option>
            <option v-for="stage in stages" :key="stage.id" :value="stage.id">
              {{ stage.stage_name }}
            </option>
          </select>
        </Field>

        <Field :label="t('inventory.requirements.issueFields.notes')" html-for="issue-notes">
          <textarea id="issue-notes" v-model="issueForm.notes" rows="2" :class="controlClasses" />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeIssue">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="issue-form" :loading="saving">
            {{ mode === 'return' ? t('inventory.requirements.return') : t('inventory.requirements.issue') }}
          </Button>
        </div>
      </template>
    </Popup>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { ClipboardList } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

interface Order {
  id: number
  order_number?: string
  order_name: string
}

interface Requirement {
  id: number
  production_order: number
  material: number
  material_name: string
  material_name_ar?: string
  material_code: string
  unit: string
  required_quantity: string
  issued_quantity: string
  remaining_quantity: string
  progress_percent: number
  is_complete: boolean
}

interface WarehouseRow {
  id: number
  name: string
  name_ar?: string
  code: string
}

interface Stage {
  id: number
  stage_name: string
}

interface IssueForm {
  warehouse: number | string
  quantity: string
  stage_execution: number | string
  notes: string
}

const { t } = useI18n()
const route = useRoute()
const { number: formatNumber } = useFormatters()
const userStore = useUserStore()
const roleKey = computed(() => {
  const raw = userStore.user?.role_key ?? userStore.user?.role ?? ''
  return raw.toLowerCase().replace(/\s+/g, '_')
})

const API = baseApiUrl

const canManage = computed(() =>
  ['admin', 'production_manager', 'production_planner', 'supervisor'].includes(roleKey.value),
)
const canOverride = computed(() =>
  ['admin', 'production_manager', 'supervisor'].includes(roleKey.value),
)

const orders = ref<Order[]>([])
const warehouses = ref<WarehouseRow[]>([])
const stages = ref<Stage[]>([])
const requirements = ref<Requirement[]>([])
const selectedOrder = ref<number | string>('')
const loading = ref(false)
const generating = ref(false)
const error = ref('')

const showIssue = ref(false)
const mode = ref<'issue' | 'return'>('issue')
const activeRequirement = ref<Requirement | null>(null)
const saving = ref(false)
const errors = ref<Record<string, string>>({})
const available = ref<string | null>(null)

const issueForm = reactive<IssueForm>({
  warehouse: '',
  quantity: '',
  stage_execution: '',
  notes: '',
})

const issueAvailableHint = computed(() => {
  if (available.value === null || !activeRequirement.value) return ''
  return t('inventory.movements.available', {
    value: formatNumber(available.value, { maximumFractionDigits: 3 }),
    unit: activeRequirement.value.unit,
  })
})

const returnHint = computed(() => {
  if (!activeRequirement.value) return ''
  return t('inventory.requirements.returnHint', {
    value: formatNumber(activeRequirement.value.issued_quantity, {
      maximumFractionDigits: 3,
    }),
    unit: activeRequirement.value.unit,
  })
})

const loadOrders = async () => {
  try {
    const [ordersResponse, warehousesResponse] = await Promise.all([
      axios.get(`${API}/production-orders/`),
      axios.get(`${API}/inventory/warehouses/`),
    ])
    orders.value = Array.isArray(ordersResponse.data)
      ? ordersResponse.data.filter((order: Order & { status?: string }) => order.status !== 'Cancelled')
      : []
    warehouses.value = Array.isArray(warehousesResponse.data) ? warehousesResponse.data : []
  } catch {
    error.value = t('inventory.requirements.loadFailed')
  }
}

const loadRequirements = async () => {
  if (!selectedOrder.value) {
    requirements.value = []
    stages.value = []
    return
  }
  loading.value = true
  error.value = ''
  try {
    const [requirementsResponse, stagesResponse] = await Promise.all([
      axios.get(`${API}/inventory/requirements/`, {
        params: { production_order: selectedOrder.value },
      }),
      axios.get(`${API}/production-order-stages/`, {
        params: { production_order: selectedOrder.value },
      }),
    ])
    requirements.value = Array.isArray(requirementsResponse.data)
      ? requirementsResponse.data
      : []
    stages.value = Array.isArray(stagesResponse.data) ? stagesResponse.data : []
  } catch {
    error.value = t('inventory.requirements.loadFailed')
  } finally {
    loading.value = false
  }
}

watch(selectedOrder, loadRequirements)

const generate = async () => {
  if (!selectedOrder.value || generating.value) return
  generating.value = true
  error.value = ''
  try {
    const { data } = await axios.post(`${API}/inventory/requirements/generate/`, {
      production_order: Number(selectedOrder.value),
    })
    requirements.value = Array.isArray(data.requirements) ? data.requirements : []
    toast.success(t('inventory.requirements.generated'))
  } catch (value) {
    const payload = (value as { response?: { data?: unknown } })?.response?.data
    if (payload && typeof payload === 'object') {
      const message = Object.values(payload as Record<string, unknown>).flat().join(' ')
      error.value = message || t('inventory.requirements.noBom')
    } else {
      error.value = t('inventory.requirements.noBom')
    }
  } finally {
    generating.value = false
  }
}

const openDialog = async (row: Requirement, nextMode: 'issue' | 'return') => {
  mode.value = nextMode
  activeRequirement.value = row
  errors.value = {}
  available.value = null
  Object.assign(issueForm, {
    warehouse: warehouses.value[0]?.id ?? '',
    quantity: nextMode === 'issue' ? row.remaining_quantity : '',
    stage_execution: '',
    notes: '',
  })
  showIssue.value = true
  await loadAvailability()
}

const openIssue = (row: Requirement) => openDialog(row, 'issue')
const openReturn = (row: Requirement) => openDialog(row, 'return')

const closeIssue = () => {
  showIssue.value = false
  activeRequirement.value = null
  mode.value = 'issue'
  errors.value = {}
}

const loadAvailability = async () => {
  const requirement = activeRequirement.value
  if (!requirement || !issueForm.warehouse) {
    available.value = null
    return
  }
  try {
    const { data } = await axios.get(`${API}/inventory/stock-balances/`, {
      params: {
        material: requirement.material,
        warehouse: issueForm.warehouse,
      },
    })
    const row = Array.isArray(data) ? data[0] : null
    available.value = row ? row.quantity : '0'
  } catch {
    available.value = null
  }
}

watch(() => issueForm.warehouse, loadAvailability)

const clearError = (field: string) => {
  delete errors.value[field]
}

const submitIssue = async () => {
  const requirement = activeRequirement.value
  if (!requirement || saving.value) return
  errors.value = {}
  if (!issueForm.warehouse) {
    errors.value.warehouse = t('validation.selectOne')
    toast.error(t('validation.fixErrors'))
    return
  }
  const quantity = Number(issueForm.quantity)
  if (!issueForm.quantity || Number.isNaN(quantity) || quantity <= 0) {
    errors.value.quantity = t('validation.positive')
    toast.error(t('validation.fixErrors'))
    return
  }

  const currentMode = mode.value

  if (currentMode === 'return' && quantity > Number(requirement.issued_quantity)) {
    errors.value.quantity = t('inventory.requirements.returnTooMuch', {
      value: formatNumber(requirement.issued_quantity, { maximumFractionDigits: 3 }),
      unit: requirement.unit,
    })
    toast.error(t('validation.fixErrors'))
    return
  }

  let allowOverIssue = false
  if (currentMode === 'issue' && quantity > Number(requirement.remaining_quantity)) {
    if (!canOverride.value) {
      errors.value.quantity = t('inventory.requirements.overIssueNotAllowed', {
        value: formatNumber(requirement.remaining_quantity, { maximumFractionDigits: 3 }),
        unit: requirement.unit,
      })
      toast.error(t('validation.fixErrors'))
      return
    }
    const confirmed = await confirmAction({
      title: t('inventory.requirements.overIssueTitle'),
      message: t('inventory.requirements.overIssueMessage', {
        value: formatNumber(requirement.remaining_quantity, { maximumFractionDigits: 3 }),
        unit: requirement.unit,
      }),
      confirmLabel: t('inventory.requirements.overIssueConfirm'),
      tone: 'danger',
    })
    if (!confirmed) return
    allowOverIssue = true
  }

  saving.value = true
  try {
    const payload: Record<string, unknown> = {
      warehouse: Number(issueForm.warehouse),
      quantity: issueForm.quantity,
      notes: issueForm.notes.trim(),
    }
    if (issueForm.stage_execution) {
      payload.stage_execution = Number(issueForm.stage_execution)
    }
    if (allowOverIssue) payload.allow_over_issue = true
    const endpoint = currentMode === 'return' ? 'return' : 'issue'
    const { data } = await axios.post(
      `${API}/inventory/requirements/${requirement.id}/${endpoint}/`,
      payload,
    )
    const index = requirements.value.findIndex((row) => row.id === requirement.id)
    if (index !== -1) requirements.value[index] = data
    toast.success(
      currentMode === 'return'
        ? t('inventory.requirements.returned')
        : t('inventory.requirements.issued'),
      requirement.material_code,
    )
    showIssue.value = false
    activeRequirement.value = null
    mode.value = 'issue'
  } catch (value) {
    const payload = (value as { response?: { data?: unknown } })?.response?.data
    if (payload && typeof payload === 'object') {
      for (const [field, message] of Object.entries(payload as Record<string, unknown>)) {
        errors.value[field] = Array.isArray(message) ? message.join(' ') : String(message)
      }
    }
    toast.error(
      currentMode === 'return'
        ? t('inventory.requirements.returnFailed')
        : t('inventory.requirements.issueFailed'),
    )
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadOrders()
  const requested = Number(route.query.order)
  if (requested && orders.value.some((order) => order.id === requested)) {
    selectedOrder.value = requested
  }
})
</script>
