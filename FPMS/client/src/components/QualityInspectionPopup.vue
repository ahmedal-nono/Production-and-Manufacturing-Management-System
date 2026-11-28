<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showQualityInspectionPopup"
      @update:visible="(value: boolean) => emitEvent('update:showQualityInspectionPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div class="relative w-full sm:max-w-sm">
          <label for="inspection-search" class="sr-only">{{ t('qualityInspection.searchLabel') }}</label>
          <Search
            class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="inspection-search"
            v-model="search"
            type="search"
            :placeholder="t('qualityInspection.searchPlaceholder')"
            :class="searchControlClasses"
          />
        </div>

        <Field :label="t('common.status')" html-for="inspection-status-filter" class="w-full sm:w-44">
          <select id="inspection-status-filter" v-model="statusFilter" :class="controlClasses">
            <option value="All Statuses">{{ t('qualityInspection.allStatuses') }}</option>
            <option value="pending">{{ enumLabel('decision', 'pending') }}</option>
            <option value="approved">{{ enumLabel('decision', 'approved') }}</option>
            <option value="rework">{{ enumLabel('decision', 'rework') }}</option>
            <option value="rejected">{{ enumLabel('decision', 'rejected') }}</option>
          </select>
        </Field>
      </div>

      <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="listLoading">{{ t('qualityInspection.loading') }}</template>
        <template v-else>
          {{
            t(
              'qualityInspection.showing',
              { shown: filteredInstructions.length, total: instructions.length },
              instructions.length,
            )
          }}
        </template>
      </p>

      <div
        v-if="listError"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        role="alert"
      >
        <p class="flex items-center gap-2">
          <AlertCircle class="size-4 shrink-0" aria-hidden="true" />
          {{ listError }}
        </p>
        <Button variant="secondary" size="sm" @click="fetchWorkOrders">
          {{ t('qualityInspection.retry') }}
        </Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('qualityInspection.columns.workOrder') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('qualityInspection.columns.name') }}</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                {{ t('qualityInspection.columns.line') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('qualityInspection.columns.dueDate') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('qualityInspection.columns.status') }}
              </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                {{ t('qualityInspection.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="listLoading" :rows="4" :cols="6" />
            <tr v-else-if="filteredInstructions.length === 0">
              <td colspan="6">
                <EmptyState
                  :icon="ClipboardCheck"
                  :title="
                    search || statusFilter !== 'All Statuses'
                      ? t('qualityInspection.emptyMatchTitle')
                      : t('qualityInspection.emptyTitle')
                  "
                  :description="
                    search || statusFilter !== 'All Statuses'
                      ? t('qualityInspection.emptyMatchHint')
                      : t('qualityInspection.emptyHint')
                  "
                >
                  <Button
                    v-if="search || statusFilter !== 'All Statuses'"
                    variant="secondary"
                    size="sm"
                    @click="clearFilters"
                  >
                    {{ t('qualityInspection.clearFilters') }}
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="item in filteredInstructions"
                :key="item.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3 font-mono text-xs text-fg-muted">WO-{{ item.id }}</td>
                <td class="px-3 py-3 font-medium text-fg">
                  <LocalizedText :en="item.product" :ar="item.productAr" :show-missing="false" />
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                  {{ item.productionLine }}
                </td>
                <td class="px-3 py-3 whitespace-nowrap text-fg-muted">{{ item.dueDate }}</td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(item.status)" dot>
                    {{ enumLabel('decision', item.status) }}
                  </Badge>
                </td>
                <td class="px-1 py-3 text-end xl:px-3">
                  <Button size="sm" @click="openStartInspectionPopup(item)">
                    <template #icon><ClipboardCheck class="size-4" aria-hidden="true" /></template>
                    {{ t('qualityInspection.startInspection') }}
                  </Button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- Mobile cards -->
      <div class="mt-3 md:hidden">
        <div v-if="listLoading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
          >
            <div class="h-4 w-1/2 rounded bg-surface-muted" />
            <div class="mt-2 h-3 w-1/3 rounded bg-surface-muted" />
            <div class="mt-4 h-9 w-full rounded bg-surface-muted" />
          </div>
        </div>

        <EmptyState
          v-else-if="filteredInstructions.length === 0"
          :icon="ClipboardCheck"
          :title="
            search || statusFilter !== 'All Statuses'
              ? t('qualityInspection.emptyMatchTitle')
              : t('qualityInspection.emptyTitle')
          "
          :description="
            search || statusFilter !== 'All Statuses'
              ? t('qualityInspection.emptyMatchHint')
              : t('qualityInspection.emptyHint')
          "
        >
          <Button
            v-if="search || statusFilter !== 'All Statuses'"
            variant="secondary"
            size="sm"
            @click="clearFilters"
          >
            {{ t('qualityInspection.clearFilters') }}
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="item in filteredInstructions"
            :key="item.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="item.product" :ar="item.productAr" />
                </p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">WO-{{ item.id }}</p>
              </div>
              <Badge :tone="statusTone(item.status)" dot>
                    {{ enumLabel('decision', item.status) }}
                  </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('qualityInspection.productionLine') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">{{ item.productionLine }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('common.dueDate') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ item.dueDate }}</dd>
              </div>
            </dl>

            <Button size="sm" block class="mt-3" @click="openStartInspectionPopup(item)">
              <template #icon><ClipboardCheck class="size-4" aria-hidden="true" /></template>
              {{ t('qualityInspection.startInspection') }}
            </Button>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Start inspection -->
    <Popup
      :title="t('qualityInspection.startInspection')"
      size="xl"
      :visible="showStartInspectionPopup"
      @update:visible="closeInspectionDialog"
    >
      <div class="rounded-card border border-line bg-surface-muted/60 p-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="font-mono text-xs text-fg-subtle">WO-{{ selectedInspection?.id }}</p>
            <p class="mt-0.5 truncate text-base font-semibold text-fg">
              <LocalizedText
                :en="selectedInspection?.product"
                :ar="selectedInspection?.productAr"
              />
            </p>
            <p class="mt-1 text-xs text-fg-muted">
              {{ selectedInspection?.productionLine }} ·
              {{ t('qualityInspection.due', { date: selectedInspection?.dueDate ?? '—' }) }}
            </p>
          </div>
          <Badge :tone="statusTone(selectedInspection?.status)" dot>
            {{ enumLabel('decision', selectedInspection?.status ?? 'pending') }}
          </Badge>
        </div>
      </div>

      <!-- Checklist -->
      <section class="mt-5">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <h3 class="text-sm font-semibold text-fg">{{ t('qualityInspection.checklist') }}</h3>
          <p v-if="checklist.length" class="text-xs text-fg-subtle">
            {{
              t('qualityInspection.answered', {
                done: checkedCount,
                total: checklist.length,
              })
            }}
          </p>
        </div>

        <ol v-if="checklist.length" class="mt-3 space-y-3">
          <li
            v-for="(item, index) in checklist"
            :key="item.jobCardId"
            class="rounded-card border border-line p-3"
          >
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div class="flex min-w-0 items-start gap-2">
                <span
                  class="tabular mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-surface-muted text-xs font-semibold text-fg-muted"
                  aria-hidden="true"
                >
                  {{ index + 1 }}
                </span>
                <p class="min-w-0 text-sm font-medium text-fg">
                  {{ pickLocalized(item.name, item.nameAr) }}
                </p>
              </div>

              <div
                role="radiogroup"
                :aria-label="t('qualityInspection.resultFor', { name: pickLocalized(item.name, item.nameAr) })"
                class="inline-flex rounded-control border border-line bg-surface-muted p-0.5"
              >
                <label
                  v-for="option in checklistStates"
                  :key="option"
                  :class="[
                    'cursor-pointer rounded-[6px] px-3 py-1.5 text-xs font-semibold transition-colors focus-within:ring-2 focus-within:ring-accent/50 focus-within:outline-none',
                    item.state === option
                      ? option === 'pass'
                        ? 'bg-success-strong text-white shadow-xs'
                        : 'bg-danger-strong text-white shadow-xs'
                      : 'text-fg-muted hover:text-fg',
                  ]"
                >
                  <input
                    type="radio"
                    class="sr-only"
                    :name="`check-${item.jobCardId}`"
                    :value="option"
                    v-model="item.state"
                  />
                  {{ option === 'pass' ? t('qualityInspection.pass') : t('qualityInspection.fail') }}
                </label>
              </div>
            </div>

            <div class="mt-3 grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
              <input
                v-model="item.note"
                type="text"
                :aria-label="t('qualityInspection.notesFor', { name: pickLocalized(item.name, item.nameAr) })"
                :placeholder="t('qualityInspection.notesPlaceholder')"
                :class="controlClasses"
              />

              <div class="min-w-0">
                <input
                  :id="`inspection-photo-${item.jobCardId}`"
                  type="file"
                  accept="image/*"
                  class="sr-only"
                  @change="handleChecklistUpload(index, $event)"
                />
                <label
                  :for="`inspection-photo-${item.jobCardId}`"
                  :class="[
                    buttonClasses('secondary', 'md'),
                    'w-full cursor-pointer focus-within:ring-2 focus-within:ring-accent/50 focus-within:outline-none sm:w-auto',
                  ]"
                >
                  <Camera class="size-4 shrink-0" aria-hidden="true" />
                  {{ item.photo ? t('qualityInspection.changePhoto') : t('qualityInspection.addPhoto') }}
                </label>
                <p v-if="item.photo" class="mt-1 max-w-44 truncate text-xs text-fg-subtle">
                  {{ item.photo.name }}
                </p>
              </div>
            </div>
          </li>
        </ol>

        <p v-else class="mt-3 rounded-card border border-dashed border-line bg-surface-muted/40 p-4 text-sm text-fg-muted">
          {{ t('qualityInspection.noJobCards') }}
        </p>
      </section>

      <!-- Measured output -->
      <section class="mt-5 border-t border-line pt-4">
        <h3 class="text-sm font-semibold text-fg">{{ t('qualityInspection.measurements') }}</h3>
        <p class="mt-1 text-xs text-fg-subtle">{{ t('qualityInspection.measurementsHint') }}</p>
        <div class="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Field
            :label="t('qualityInspection.fields.inspectedQuantity')"
            html-for="inspection-inspected-qty"
          >
            <input
              id="inspection-inspected-qty"
              v-model.number="measurements.inspectedQuantity"
              type="number"
              min="0"
              inputmode="numeric"
              :class="controlClasses"
            />
          </Field>

          <Field :label="t('qualityInspection.fields.sampleSize')" html-for="inspection-sample-size">
            <input
              id="inspection-sample-size"
              v-model.number="measurements.sampleSize"
              type="number"
              min="0"
              inputmode="numeric"
              :class="controlClasses"
            />
          </Field>

          <Field
            :label="t('qualityInspection.fields.defectQuantity')"
            html-for="inspection-defect-qty"
          >
            <input
              id="inspection-defect-qty"
              v-model.number="measurements.defectQuantity"
              type="number"
              min="0"
              inputmode="numeric"
              :class="controlClasses"
            />
          </Field>

          <Field :label="t('qualityInspection.fields.lotNumber')" html-for="inspection-lot-number">
            <input
              id="inspection-lot-number"
              v-model="measurements.lotNumber"
              type="text"
              maxlength="64"
              :placeholder="t('qualityInspection.placeholders.lotNumber')"
              :class="controlClasses"
            />
          </Field>
        </div>
      </section>

      <!-- Defect logging -->
      <section class="mt-5 border-t border-line pt-4">
        <h3 class="text-sm font-semibold text-fg">{{ t('qualityInspection.defectLogging') }}</h3>
        <div class="mt-3 grid gap-4 sm:grid-cols-2">
          <Field :label="t('qualityInspection.fields.defectType')" html-for="inspection-defect-type">
            <select id="inspection-defect-type" v-model="defect.type" :class="controlClasses">
              <option disabled value="">{{ t('qualityInspection.placeholders.selectType') }}</option>
              <option value="Material Flaw">{{ enumLabel('defectCategory', 'Material Flaw') }}</option>
              <option value="Dimension Error">{{ enumLabel('defectCategory', 'Dimension Error') }}</option>
              <option value="Assembly Fault">{{ enumLabel('defectCategory', 'Assembly Fault') }}</option>
            </select>
          </Field>

          <Field :label="t('qualityInspection.fields.severity')">
            <div
              role="radiogroup"
              :aria-label="t('qualityInspection.severityLabel')"
              class="flex flex-wrap items-center gap-2"
            >
              <label
                v-for="option in severityOptions"
                :key="option"
                :class="[
                  'cursor-pointer rounded-control border px-3 py-2 text-sm font-medium transition-colors focus-within:ring-2 focus-within:ring-accent/50 focus-within:outline-none',
                  defect.severity === option
                    ? 'border-accent bg-accent-soft text-accent'
                    : 'border-line-strong bg-surface text-fg-muted hover:bg-surface-hover',
                ]"
              >
                <input
                  type="radio"
                  class="sr-only"
                  name="inspection-defect-severity"
                  :value="option"
                  v-model="defect.severity"
                />
                {{ enumLabel('severity', option) }}
              </label>
            </div>
          </Field>

          <Field
            class="sm:col-span-2"
            :label="t('qualityInspection.fields.affectedComponent')"
            html-for="inspection-defect-component"
          >
            <input
              id="inspection-defect-component"
              v-model="defect.component"
              type="text"
              :placeholder="t('qualityInspection.placeholders.component')"
              :class="controlClasses"
            />
          </Field>

          <Field
            class="sm:col-span-2"
            :label="t('qualityInspection.fields.description')"
            html-for="inspection-defect-description"
          >
            <textarea
              id="inspection-defect-description"
              v-model="defect.description"
              rows="3"
              :placeholder="t('qualityInspection.placeholders.description')"
              :class="textareaClasses"
            />
          </Field>
        </div>
      </section>

      <!-- Final decision -->
      <section class="mt-5 border-t border-line pt-4">
        <h3 class="text-sm font-semibold text-fg">{{ t('qualityInspection.finalDecision') }}</h3>
        <div
          role="radiogroup"
          :aria-label="t('qualityInspection.finalDecision')"
          class="mt-3 grid gap-3 sm:grid-cols-3"
        >
          <label
            v-for="option in decisionOptions"
            :key="option.value"
            :class="[
              'flex cursor-pointer items-center gap-3 rounded-card border p-3 transition-colors focus-within:ring-2 focus-within:ring-accent/50 focus-within:outline-none',
              decision === option.value
                ? option.activeClasses
                : 'border-line bg-surface text-fg-muted hover:bg-surface-hover',
            ]"
          >
            <input
              type="radio"
              class="sr-only"
              name="inspection-final-decision"
              :value="option.value"
              v-model="decision"
            />
            <component :is="option.icon" class="size-5 shrink-0" aria-hidden="true" />
            <span class="min-w-0">
              <span class="block text-sm font-semibold">{{ option.label }}</span>
              <span class="block text-xs opacity-80">{{ option.description }}</span>
            </span>
            <Check v-if="decision === option.value" class="ms-auto size-4 shrink-0" aria-hidden="true" />
          </label>
        </div>
      </section>

      <p
        v-if="submitError"
        class="mt-4 flex items-start gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger"
        role="alert"
      >
        <AlertCircle class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span>{{ submitError }}</span>
      </p>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-fg-subtle">
            {{
              t('qualityInspection.answeredItems', {
                done: checkedCount,
                total: checklist.length,
              })
            }}
          </p>
          <div class="flex flex-col-reverse gap-2 sm:flex-row">
            <Button variant="secondary" :disabled="submitting" @click="closeInspectionDialog(false)">
              {{ t('qualityInspection.cancel') }}
            </Button>
            <Button :loading="submitting" @click="submitInspection">
              {{ t('qualityInspection.submit') }}
            </Button>
          </div>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  AlertCircle,
  Camera,
  Check,
  ClipboardCheck,
  Search,
  ShieldCheck,
  Wrench,
  XCircle,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { buttonClasses } from '@/ui/button'
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { useReworkStore } from '@/stores/useRework'
import notificationStore from '@/stores/notificationStore'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { date: formatDate } = useFormatters()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

const API_BASE = baseApiUrl

const reworkStore = useReworkStore()

const showStartInspectionPopup = ref(false)

interface WorkOrderRow {
  id: number
  product: string
  productAr: string
  productionLine: string
  dueDate: string
  status: string
}

interface ChecklistRow {
  jobCardId: number
  name: string
  nameAr: string
  state: '' | 'pass' | 'fail'
  note: string
  photo: File | null
}

const selectedInspection = ref<WorkOrderRow | null>(null)

const workOrderRows = ref<
  {
    id: number
    name: string
    name_ar?: string | null
    due_date: string | null
    production_line_name: string | null
    production_line_name_ar?: string | null
    latest_decision: string | null
  }[]
>([])
const listLoading = ref(false)
const listError = ref('')

const search = ref('')
const statusFilter = ref('All Statuses')

const checklistStates = ['pass', 'fail'] as const
const severityOptions = ['Critical', 'Major', 'Minor'] as const

// Machine keys so filters and tones never depend on the display language.
const statusLabel = (decision: string | null): string => {
  switch (decision) {
    case 'approve':
      return 'approved'
    case 'rework':
      return 'rework'
    case 'reject':
      return 'rejected'
    default:
      return 'pending'
  }
}

const statusTone = (status?: string): BadgeTone => {
  switch (status) {
    case 'approved':
      return 'success'
    case 'rework':
      return 'warning'
    case 'rejected':
      return 'danger'
    default:
      return 'neutral'
  }
}

const instructions = computed(() =>
  workOrderRows.value.map((row) => ({
    id: row.id,
    product: row.name,
    productAr: row.name_ar ?? '',
    productionLine:
      pickLocalized(row.production_line_name, row.production_line_name_ar) ||
      t('qualityInspection.unknownLine'),
    dueDate: formatDate(row.due_date),
    status: statusLabel(row.latest_decision),
  })),
)

const filteredInstructions = computed(() =>
  instructions.value.filter((item) => {
    const q = search.value.trim().toLowerCase()
    const matchSearch =
      !q ||
      item.product.toLowerCase().includes(q) ||
      item.productAr.toLowerCase().includes(q) ||
      String(item.id).includes(q) ||
      item.productionLine.toLowerCase().includes(q)
    const matchStatus =
      statusFilter.value === 'All Statuses' || item.status === statusFilter.value
    return matchSearch && matchStatus
  }),
)

const clearFilters = () => {
  search.value = ''
  statusFilter.value = 'All Statuses'
}

const fetchWorkOrders = async () => {
  listError.value = ''
  listLoading.value = true
  try {
    const { data } = await axios.get(`${API_BASE}/workorders/`)
    workOrderRows.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching work orders:', error)
    listError.value = t('qualityInspection.loadFailed')
  } finally {
    listLoading.value = false
  }
}

const checklist = ref<ChecklistRow[]>([])

const defect = ref({
  type: '',
  severity: '',
  component: '',
  description: '',
})

const measurements = ref({
  inspectedQuantity: 0,
  sampleSize: 0,
  defectQuantity: 0,
  lotNumber: '',
})

const decision = ref<'' | 'approve' | 'rework' | 'reject'>('')
const submitting = ref(false)
const submitError = ref('')

const checkedCount = computed(() => checklist.value.filter((item) => item.state !== '').length)

const decisionOptions = computed(() => [
  {
    value: 'approve' as const,
    label: t('qualityInspection.decisions.approve'),
    description: t('qualityInspection.decisions.approveHint'),
    icon: ShieldCheck,
    activeClasses: 'border-success bg-success-soft text-success',
  },
  {
    value: 'rework' as const,
    label: t('qualityInspection.decisions.rework'),
    description: t('qualityInspection.decisions.reworkHint'),
    icon: Wrench,
    activeClasses: 'border-warning bg-warning-soft text-warning',
  },
  {
    value: 'reject' as const,
    label: t('qualityInspection.decisions.reject'),
    description: t('qualityInspection.decisions.rejectHint'),
    icon: XCircle,
    activeClasses: 'border-danger bg-danger-soft text-danger',
  },
])

const closeInspectionDialog = (value: boolean) => {
  showStartInspectionPopup.value = value
  if (!value) submitError.value = ''
}

const openStartInspectionPopup = async (inspection: WorkOrderRow) => {
  submitError.value = ''
  decision.value = ''
  defect.value = { type: '', severity: '', component: '', description: '' }
  measurements.value = {
    inspectedQuantity: 0,
    sampleSize: 0,
    defectQuantity: 0,
    lotNumber: '',
  }
  checklist.value = []
  selectedInspection.value = inspection
  try {
    const { data } = await axios.get(`${API_BASE}/workorders/${inspection.id}/`)
    checklist.value = (data.job_cards || []).map(
      (card: { id: number; task_name: string; task_name_ar?: string }): ChecklistRow => ({
        jobCardId: card.id,
        name: card.task_name,
        nameAr: card.task_name_ar ?? '',
        state: '',
        note: '',
        photo: null,
      }),
    )
    showStartInspectionPopup.value = true
  } catch (error) {
    console.error('Error fetching work order details:', error)
    toast.error(t('qualityInspection.jobCardsFailed'))
  }
}

const handleChecklistUpload = (index: number, event: Event) => {
  const target = event.target as HTMLInputElement | null
  if (target && target.files && target.files[0]) {
    checklist.value[index].photo = target.files[0]
  }
}

const submitInspection = async () => {
  if (!selectedInspection.value) {
    submitError.value = t('qualityInspection.noSelectedWorkOrder')
    return
  }
  if (!decision.value) {
    submitError.value = t('qualityInspection.decisionRequired')
    return
  }

  if (decision.value === 'approve') {
    if (checklist.value.some((item) => !item.state)) {
      submitError.value = t('qualityInspection.answerAllRequired')
      return
    }
    if (!measurements.value.inspectedQuantity) {
      submitError.value = t('qualityInspection.inspectedRequired')
      return
    }
  }

  if (
    measurements.value.sampleSize &&
    measurements.value.inspectedQuantity &&
    measurements.value.sampleSize > measurements.value.inspectedQuantity
  ) {
    submitError.value = t('qualityInspection.sampleExceedsInspected')
    return
  }
  if (
    measurements.value.inspectedQuantity &&
    measurements.value.defectQuantity > measurements.value.inspectedQuantity
  ) {
    submitError.value = t('qualityInspection.defectsExceedInspected')
    return
  }

  submitting.value = true
  submitError.value = ''

  try {
    const payload = {
      inspected_quantity: measurements.value.inspectedQuantity || 0,
      sample_size: measurements.value.sampleSize || 0,
      defect_quantity: measurements.value.defectQuantity || 0,
      lot_number: measurements.value.lotNumber,
    }

    // Open the inspection as pending: the checklist is filled first and the
    // quality sign-off is recorded afterwards, so an approval can never skip
    // an unanswered checkpoint.
    const { data } = await axios.post(`${API_BASE}/inspections/`, {
      work_order: selectedInspection.value.id,
      defect_type: defect.value.type,
      severity: defect.value.severity.toLowerCase(),
      affected_component: defect.value.component,
      description: defect.value.description,
      ...payload,
    })

    const serverItems: { id: number; job_card: { id: number } }[] = data.checklist_items || []

    for (const row of checklist.value) {
      const serverItem = serverItems.find((item) => item.job_card?.id === row.jobCardId)
      if (!serverItem) continue
      if (!row.state && !row.note && !row.photo) continue

      if (row.photo) {
        const formData = new FormData()
        if (row.state) formData.append('state', row.state)
        if (row.note) formData.append('note', row.note)
        formData.append('photo', row.photo)
        await axios.patch(`${API_BASE}/checklist/${serverItem.id}/`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      } else {
        const itemPayload: Record<string, string> = {}
        if (row.state) itemPayload.state = row.state
        if (row.note) itemPayload.note = row.note
        await axios.patch(`${API_BASE}/checklist/${serverItem.id}/`, itemPayload)
      }
    }

    // Record the inspector's decision once the checklist is complete.
    await axios.patch(`${API_BASE}/inspections/${data.id}/`, {
      final_decision: decision.value,
      ...payload,
    })

    if (decision.value === 'rework') {
      await reworkStore.fetchReworks()
    }

    notificationStore.addNotification(
      t('qualityInspection.submittedNotification', { id: selectedInspection.value.id }),
      'success',
      'manager',
    )

    toast.success(
      t('qualityInspection.submitted'),
      `WO-${selectedInspection.value.id}`,
    )
    showStartInspectionPopup.value = false
    await fetchWorkOrders()
  } catch (error: any) {
    console.error('Error submitting inspection:', error)
    const data = error?.response?.data
    submitError.value =
      (typeof data === 'object' && data
        ? Object.values(data).flat().join(' ')
        : '') || t('qualityInspection.submitFailed')
  } finally {
    submitting.value = false
  }
}

defineProps<{
  showQualityInspectionPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits(['close', 'submit', 'update:showQualityInspectionPopup'])

onMounted(() => {
  fetchWorkOrders()
})
</script>
