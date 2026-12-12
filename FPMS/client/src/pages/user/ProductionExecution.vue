<template>
  <div>
    <PageHeader :title="t('executionPage.title')" :description="t('executionPage.description')" />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 space-y-4">
      <!-- Card 1: production order selector and stage execution -->
      <section
        v-if="current === 'stages'"
        class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5"
      >
        <div class="grid gap-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <Field :label="t('executionPage.filters.order')" html-for="execution-order">
            <select id="execution-order" v-model="selectedOrder" :class="controlClasses">
              <option value="">{{ t('executionPage.allOrders') }}</option>
              <option v-for="order in openOrders" :key="order.id" :value="order.id">
                {{ order.order_number || `PO-${order.id}` }} — {{ pickLocalized(order.order_name, order.order_name_ar) }}
              </option>
            </select>
          </Field>
          <Button variant="secondary" :loading="stagesLoading" @click="loadStages">
            {{ t('executionPage.refresh') }}
          </Button>
        </div>

        <p v-if="stagesError" class="mt-3 text-sm text-danger" role="alert">{{ stagesError }}</p>

        <div class="mt-4 overflow-x-auto rounded-card border border-line">
          <table class="w-full min-w-[46rem] text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">#</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.stage') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.workCenter') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.status') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.output') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.actualStart') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.actualEnd') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('common.actions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-if="stagesLoading">
                <td colspan="8" class="px-3 py-6 text-center text-fg-muted">
                  {{ t('executionPage.loading') }}
                </td>
              </tr>
              <tr v-else-if="stages.length === 0">
                <td colspan="8" class="px-3 py-6 text-center text-fg-muted">
                  {{ t('executionPage.emptyStages') }}
                </td>
              </tr>
              <template v-else>
                <tr v-for="stage in stages" :key="stage.id">
                  <td class="px-3 py-2.5 font-mono text-xs text-fg-muted">{{ stage.sequence }}</td>
                  <td class="px-3 py-2.5 font-medium text-fg">
                    <LocalizedText :en="stage.stage_name" :ar="stage.stage_name_ar" />
                  </td>
                  <td class="px-3 py-2.5 text-fg-muted">
                    <LocalizedText
                      v-if="stage.assigned_work_center_name || stage.assigned_work_center_name_ar"
                      :en="stage.assigned_work_center_name"
                      :ar="stage.assigned_work_center_name_ar"
                    />
                    <span v-else>—</span>
                  </td>
                  <td class="px-3 py-2.5">
                    <select
                      v-model="stageDraft[stage.id].status"
                      class="w-full rounded-control border border-line bg-surface px-2 py-1.5 text-xs"
                      :aria-label="t('executionPage.columns.status')"
                      @change="saveStage(stage)"
                    >
                      <option v-for="value in stageStatuses" :key="value" :value="value">
                        {{ enumLabel('stageStatus', value) }}
                      </option>
                    </select>
                  </td>
                  <td class="px-3 py-2.5 text-fg">
                    {{ stage.quantity_out }} / {{ stage.quantity_scrapped }}
                  </td>
                  <td class="px-3 py-2.5">
                    <input
                      v-model="stageDraft[stage.id].actual_start"
                      type="datetime-local"
                      class="rounded-control border border-line bg-surface px-2 py-1.5 text-xs"
                      :aria-label="t('executionPage.columns.actualStart')"
                      @change="saveStage(stage)"
                    />
                  </td>
                  <td class="px-3 py-2.5">
                    <input
                      v-model="stageDraft[stage.id].actual_end"
                      type="datetime-local"
                      class="rounded-control border border-line bg-surface px-2 py-1.5 text-xs"
                      :aria-label="t('executionPage.columns.actualEnd')"
                      @change="saveStage(stage)"
                    />
                  </td>
                  <td class="px-3 py-2.5 text-end">
                    <div class="flex items-center justify-end gap-1">
                      <Button
                        v-if="stage.status === 'Awaiting Approval' && canApprove"
                        size="sm"
                        @click="approveStage(stage)"
                      >
                        {{ t('executionPage.approveStage') }}
                      </Button>
                      <Button size="sm" variant="secondary" :loading="savingStage === stage.id" @click="saveStage(stage)">
                        {{ t('actions.save') }}
                      </Button>
                    </div>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <div v-if="selectedOrder" class="mt-4 overflow-hidden rounded-card border border-line">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-muted/50 px-3 py-2.5">
            <div>
              <h2 class="text-sm font-semibold text-fg">{{ t('executionPage.materials.title') }}</h2>
              <p class="mt-0.5 text-xs text-fg-subtle">{{ t('executionPage.materials.hint') }}</p>
            </div>
            <RouterLink
              :to="{ path: '/inventory', query: { tab: 'requirements', order: String(selectedOrder) } }"
              class="text-xs font-semibold text-accent hover:underline"
            >
              {{ t('executionPage.materials.manage') }}
            </RouterLink>
          </div>

          <p v-if="requirementsLoading" class="px-3 py-5 text-sm text-fg-muted">
            {{ t('executionPage.loading') }}
          </p>
          <p v-else-if="requirements.length === 0" class="px-3 py-5 text-sm text-fg-muted">
            {{ t('executionPage.materials.empty') }}
          </p>
          <div v-else class="overflow-x-auto">
            <table class="w-full min-w-[34rem] text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2 font-semibold">{{ t('inventory.requirements.columns.material') }}</th>
                  <th scope="col" class="px-3 py-2 text-end font-semibold">{{ t('executionPage.materials.required') }}</th>
                  <th scope="col" class="px-3 py-2 text-end font-semibold">{{ t('executionPage.materials.issued') }}</th>
                  <th scope="col" class="px-3 py-2 text-end font-semibold">{{ t('executionPage.materials.remaining') }}</th>
                  <th scope="col" class="px-3 py-2 font-semibold">{{ t('inventory.requirements.columns.status') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-for="row in requirements" :key="row.id">
                  <td class="px-3 py-2.5">
                    <p class="font-medium text-fg">
                      <LocalizedText :en="row.material_name" :ar="row.material_name_ar" />
                    </p>
                    <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ row.material_code }} · {{ row.unit }}</p>
                  </td>
                  <td class="tabular px-3 py-2.5 text-end text-fg">
                    {{ formatNumber(row.required_quantity, { maximumFractionDigits: 3 }) }}
                  </td>
                  <td class="tabular px-3 py-2.5 text-end text-fg-muted">
                    {{ formatNumber(row.issued_quantity, { maximumFractionDigits: 3 }) }}
                  </td>
                  <td
                    class="tabular px-3 py-2.5 text-end"
                    :class="Number(row.remaining_quantity) > 0 ? 'text-warning' : 'text-fg-muted'"
                  >
                    {{ formatNumber(row.remaining_quantity, { maximumFractionDigits: 3 }) }}
                  </td>
                  <td class="px-3 py-2.5">
                    <Badge :tone="row.is_complete ? 'success' : 'warning'" dot>
                      {{ row.is_complete ? t('inventory.requirements.status.complete') : t('inventory.requirements.status.open') }}
                    </Badge>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div v-if="stageIssues.length" class="border-t border-line px-3 py-3">
            <h3 class="text-xs font-semibold tracking-wide text-fg-muted uppercase">
              {{ t('executionPage.materials.byStage') }}
            </h3>
            <ul class="mt-2 grid gap-2 sm:grid-cols-2">
              <li
                v-for="row in stageIssues"
                :key="row.key"
                class="flex items-center justify-between gap-2 rounded-control border border-line bg-surface-muted/40 px-2.5 py-1.5 text-xs"
              >
                <span class="min-w-0 truncate text-fg-muted">{{ row.stage }} · {{ row.code }}</span>
                <span class="tabular shrink-0 font-medium text-fg">
                  {{ formatNumber(row.quantity, { maximumFractionDigits: 3 }) }} {{ row.unit }}
                </span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <!-- Card 2: shift logs -->
      <template v-else-if="current === 'logs'">
        <section class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
          <h2 class="text-sm font-semibold text-fg">{{ t('executionPage.logForm.title') }}</h2>
          <p class="mt-1 text-xs text-fg-subtle">{{ t('executionPage.logForm.hint') }}</p>

          <div class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Field :label="t('common.date')" html-for="log-date">
              <input id="log-date" v-model="logForm.date" type="date" :class="controlClasses" />
            </Field>
            <Field :label="t('executionPage.fields.shift')" html-for="log-shift">
              <select id="log-shift" v-model="logForm.shift" :class="controlClasses">
                <option value="">{{ t('executionPage.selectPlaceholder') }}</option>
                <option v-for="shift in shifts" :key="shift.id" :value="shift.id">
                  {{ pickLocalized(shift.name, shift.name_ar) }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.fields.line')" html-for="log-line">
              <select id="log-line" v-model="logForm.production_line" :class="controlClasses">
                <option value="">{{ t('executionPage.selectPlaceholder') }}</option>
                <option v-for="line in lines" :key="line.id" :value="line.id">
                  {{ pickLocalized(line.line_name, line.line_name_ar) }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.filters.order')" html-for="log-order">
              <select id="log-order" v-model="logForm.production_order" :class="controlClasses">
                <option value="">{{ t('executionPage.none') }}</option>
                <option v-for="order in openOrders" :key="order.id" :value="order.id">
                  {{ order.order_number || `PO-${order.id}` }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.fields.good')" html-for="log-good">
              <input id="log-good" v-model.number="logForm.quantity_good" type="number" min="0" :class="controlClasses" />
            </Field>
            <Field :label="t('executionPage.fields.scrap')" html-for="log-scrap">
              <input id="log-scrap" v-model.number="logForm.quantity_scrapped" type="number" min="0" :class="controlClasses" />
            </Field>
            <Field :label="t('executionPage.fields.rework')" html-for="log-rework">
              <input id="log-rework" v-model.number="logForm.quantity_reworked" type="number" min="0" :class="controlClasses" />
            </Field>
            <Field :label="t('common.notes')" html-for="log-notes">
              <input id="log-notes" v-model="logForm.notes" type="text" :class="controlClasses" />
            </Field>
          </div>

          <p v-if="logError" class="mt-3 text-sm text-danger" role="alert">{{ logError }}</p>

          <div class="mt-4 flex justify-end">
            <Button :loading="savingLog" @click="submitLog">{{ t('executionPage.logForm.save') }}</Button>
          </div>
        </section>

        <section class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <h2 class="text-sm font-semibold text-fg">{{ t('executionPage.logList.title') }}</h2>
            <Button variant="secondary" size="sm" :loading="logsLoading" @click="loadLogs">
              {{ t('executionPage.refresh') }}
            </Button>
          </div>

          <div class="mt-3 overflow-x-auto rounded-card border border-line">
            <table class="w-full min-w-[48rem] text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('common.date') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.shift') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.line') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.filters.order') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.good') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.scrap') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.rework') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.columns.operator') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-if="logsLoading">
                  <td colspan="8" class="px-3 py-6 text-center text-fg-muted">{{ t('executionPage.loading') }}</td>
                </tr>
                <tr v-else-if="logs.length === 0">
                  <td colspan="8" class="px-3 py-6 text-center text-fg-muted">{{ t('executionPage.emptyLogs') }}</td>
                </tr>
                <template v-else>
                  <tr v-for="log in logs" :key="log.id">
                    <td class="px-3 py-2.5 text-fg">{{ log.date }}</td>
                    <td class="px-3 py-2.5 text-fg-muted">
                      <LocalizedText :en="log.shift_name" :ar="log.shift_name_ar" />
                    </td>
                    <td class="px-3 py-2.5 text-fg-muted">
                      <LocalizedText :en="log.production_line_name" :ar="log.production_line_name_ar" />
                    </td>
                    <td class="px-3 py-2.5 font-mono text-xs text-fg-muted">
                      {{ log.production_order_number || '—' }}
                    </td>
                    <td class="px-3 py-2.5 font-semibold text-success">{{ log.quantity_good }}</td>
                    <td class="px-3 py-2.5 text-danger">{{ log.quantity_scrapped }}</td>
                    <td class="px-3 py-2.5 text-warning">{{ log.quantity_reworked }}</td>
                    <td class="px-3 py-2.5 text-fg-muted">{{ log.operator_name || '—' }}</td>
                  </tr>
                </template>
              </tbody>
            </table>
          </div>
        </section>
      </template>

      <!-- Card 3: downtime -->
      <template v-else>
        <section class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
          <h2 class="text-sm font-semibold text-fg">{{ t('executionPage.downtimeForm.title') }}</h2>
          <p class="mt-1 text-xs text-fg-subtle">{{ t('executionPage.downtimeForm.hint') }}</p>

          <div class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Field :label="t('executionPage.fields.line')" html-for="downtime-line">
              <select id="downtime-line" v-model="downtimeForm.production_line" :class="controlClasses">
                <option value="">{{ t('executionPage.selectPlaceholder') }}</option>
                <option v-for="line in lines" :key="line.id" :value="line.id">
                  {{ pickLocalized(line.line_name, line.line_name_ar) }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.filters.order')" html-for="downtime-order">
              <select id="downtime-order" v-model="downtimeForm.production_order" :class="controlClasses">
                <option value="">{{ t('executionPage.none') }}</option>
                <option v-for="order in openOrders" :key="order.id" :value="order.id">
                  {{ order.order_number || `PO-${order.id}` }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.fields.reason')" html-for="downtime-reason">
              <select id="downtime-reason" v-model="downtimeForm.reason" :class="controlClasses">
                <option v-for="reason in downtimeReasons" :key="reason" :value="reason">
                  {{ enumLabel('downtimeReason', reason) }}
                </option>
              </select>
            </Field>
            <Field :label="t('executionPage.fields.startedAt')" html-for="downtime-start">
              <input id="downtime-start" v-model="downtimeForm.started_at" type="datetime-local" :class="controlClasses" />
            </Field>
            <Field :label="t('executionPage.fields.endedAt')" html-for="downtime-end">
              <input id="downtime-end" v-model="downtimeForm.ended_at" type="datetime-local" :class="controlClasses" />
            </Field>
            <Field :label="t('common.notes')" html-for="downtime-notes">
              <input id="downtime-notes" v-model="downtimeForm.notes" type="text" :class="controlClasses" />
            </Field>
          </div>

          <p v-if="downtimeError" class="mt-3 text-sm text-danger" role="alert">{{ downtimeError }}</p>

          <div class="mt-4 flex justify-end">
            <Button :loading="savingDowntime" @click="submitDowntime">
              {{ t('executionPage.downtimeForm.save') }}
            </Button>
          </div>
        </section>

        <section class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <h2 class="text-sm font-semibold text-fg">{{ t('executionPage.downtimeList.title') }}</h2>
            <Button variant="secondary" size="sm" :loading="downtimeLoading" @click="loadDowntime">
              {{ t('executionPage.refresh') }}
            </Button>
          </div>

          <div class="mt-3 overflow-x-auto rounded-card border border-line">
            <table class="w-full min-w-[42rem] text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.line') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.filters.order') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.reason') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.startedAt') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.endedAt') }}</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('executionPage.fields.duration') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-if="downtimeLoading">
                  <td colspan="6" class="px-3 py-6 text-center text-fg-muted">{{ t('executionPage.loading') }}</td>
                </tr>
                <tr v-else-if="downtimes.length === 0">
                  <td colspan="6" class="px-3 py-6 text-center text-fg-muted">{{ t('executionPage.emptyDowntime') }}</td>
                </tr>
                <template v-else>
                  <tr v-for="event in downtimes" :key="event.id">
                    <td class="px-3 py-2.5 text-fg-muted">
                      <LocalizedText :en="event.production_line_name" :ar="event.production_line_name_ar" />
                    </td>
                    <td class="px-3 py-2.5 font-mono text-xs text-fg-muted">
                      {{ event.production_order_number || '—' }}
                    </td>
                    <td class="px-3 py-2.5">
                      <Badge tone="warning">{{ enumLabel('downtimeReason', event.reason) }}</Badge>
                    </td>
                    <td class="px-3 py-2.5 text-fg-muted">{{ formatDateTime(event.started_at) }}</td>
                    <td class="px-3 py-2.5 text-fg-muted">{{ formatDateTime(event.ended_at) }}</td>
                    <td class="px-3 py-2.5 text-fg">{{ event.duration_minutes }} {{ t('jobCards.minutes') }}</td>
                  </tr>
                </template>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { useUserStore } from '@/stores/user'
import { useTabQuery } from '@/composables/useTabQuery'
import { useFormatters } from '@/composables/useFormatters'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()
const { dateTime: formatDateTime, number: formatNumber } = useFormatters()

const API = baseApiUrl

const TAB_VALUES = ['stages', 'logs', 'downtime'] as const
const { current, setTab } = useTabQuery([...TAB_VALUES], 'stages')

const tabs = computed<TabItem[]>(() => [
  { label: t('executionPage.tabs.stages'), value: 'stages' },
  { label: t('executionPage.tabs.logs'), value: 'logs' },
  { label: t('executionPage.tabs.downtime'), value: 'downtime' },
])

interface Shift {
  id: number
  name: string
  name_ar?: string
}
interface Line {
  id: number
  line_name: string
  line_name_ar?: string
}
interface Order {
  id: number
  order_number?: string | null
  order_name: string
  order_name_ar?: string
  status: string
  production_line?: number | null
}
interface Stage {
  id: number
  stage_name: string
  stage_name_ar?: string
  sequence: number
  status: string
  quantity_out: number
  quantity_scrapped: number
  actual_start?: string | null
  actual_end?: string | null
  assigned_work_center_name?: string | null
  assigned_work_center_name_ar?: string | null
}
interface Requirement {
  id: number
  material_name: string
  material_name_ar?: string
  material_code: string
  unit: string
  required_quantity: string
  issued_quantity: string
  remaining_quantity: string
  is_complete: boolean
}
interface StageIssue {
  key: string
  stage: string
  code: string
  unit: string
  quantity: number
}
interface ProductionLogRow {
  id: number
  date: string
  shift_name: string
  shift_name_ar?: string
  production_line_name: string
  production_line_name_ar?: string
  production_order_number?: string | null
  quantity_good: number
  quantity_scrapped: number
  quantity_reworked: number
  operator_name?: string | null
}
interface DowntimeRow {
  id: number
  production_line_name: string
  production_line_name_ar?: string
  production_order_number?: string | null
  reason: string
  started_at: string
  ended_at?: string | null
  duration_minutes: number
}

const shifts = ref<Shift[]>([])
const lines = ref<Line[]>([])
const orders = ref<Order[]>([])
const openOrders = computed(() =>
  orders.value.filter((order) => !['Completed', 'Cancelled'].includes(order.status)),
)

const stageStatuses = ['Pending', 'In Progress', 'On Hold', 'Awaiting Approval', 'Completed', 'Cancelled']
const userStore = useUserStore()
const canApprove = computed(() =>
  ['Admin', 'Production Manager', 'Supervisor'].includes(userStore.user?.role ?? ''),
)
const downtimeReasons = [
  'breakdown',
  'setup',
  'material_shortage',
  'quality',
  'operator',
  'planned_maintenance',
  'utility',
  'other',
]

const selectedOrder = ref<number | string>('')
const stages = ref<Stage[]>([])
const stageDraft = reactive<Record<number, { status: string; actual_start: string; actual_end: string }>>(
  {},
)
const stagesLoading = ref(false)
const stagesError = ref('')
const savingStage = ref<number | null>(null)

const requirements = ref<Requirement[]>([])
const requirementsLoading = ref(false)
const stageIssues = ref<StageIssue[]>([])

const logs = ref<ProductionLogRow[]>([])
const logsLoading = ref(false)
const logError = ref('')
const savingLog = ref(false)
const logForm = reactive({
  date: new Date().toISOString().slice(0, 10),
  shift: '' as number | string,
  production_line: '' as number | string,
  production_order: '' as number | string,
  quantity_good: 0,
  quantity_scrapped: 0,
  quantity_reworked: 0,
  notes: '',
})

const downtimes = ref<DowntimeRow[]>([])
const downtimeLoading = ref(false)
const downtimeError = ref('')
const savingDowntime = ref(false)
const downtimeForm = reactive({
  production_line: '' as number | string,
  production_order: '' as number | string,
  reason: 'breakdown',
  started_at: '',
  ended_at: '',
  notes: '',
})

const toLocalInput = (value?: string | null) => {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`
}

const toApiDate = (value: string) => (value ? new Date(value).toISOString() : null)

const loadReference = async () => {
  try {
    const [shiftRes, lineRes, orderRes] = await Promise.all([
      axios.get(`${API}/shifts/`),
      axios.get(`${API}/production-lines/`),
      axios.get(`${API}/production-orders/`),
    ])
    shifts.value = Array.isArray(shiftRes.data) ? shiftRes.data : []
    lines.value = Array.isArray(lineRes.data) ? lineRes.data : []
    orders.value = Array.isArray(orderRes.data) ? orderRes.data : []
    if (!logForm.shift && shifts.value.length) logForm.shift = shifts.value[0].id
  } catch (error) {
    console.error('Failed to load execution reference data:', error)
  }
}

const loadStages = async () => {
  stagesLoading.value = true
  stagesError.value = ''
  try {
    const params: Record<string, unknown> = {}
    if (selectedOrder.value !== '') params.production_order = selectedOrder.value
    const { data } = await axios.get(`${API}/production-order-stages/`, { params })
    const rows: Stage[] = Array.isArray(data) ? data : []
    const drafts: Record<number, { status: string; actual_start: string; actual_end: string }> = {}
    for (const stage of rows) {
      drafts[stage.id] = {
        status: stage.status,
        actual_start: toLocalInput(stage.actual_start),
        actual_end: toLocalInput(stage.actual_end),
      }
    }
    stages.value = rows
    Object.assign(stageDraft, drafts)
  } catch (error) {
    stagesError.value = t('executionPage.loadFailed')
    console.error('Failed to load stages:', error)
  } finally {
    stagesLoading.value = false
  }
}

const loadRequirements = async () => {
  if (!selectedOrder.value) {
    requirements.value = []
    return
  }
  requirementsLoading.value = true
  try {
    const { data } = await axios.get(`${API}/inventory/requirements/`, {
      params: { production_order: selectedOrder.value },
    })
    requirements.value = Array.isArray(data) ? data : []
  } catch (error) {
    requirements.value = []
    console.error('Failed to load material requirements:', error)
  } finally {
    requirementsLoading.value = false
  }
}

const loadStageIssues = async () => {
  stageIssues.value = []
  if (!selectedOrder.value) return
  try {
    const { data } = await axios.get(`${API}/inventory/stock-movements/`, {
      params: { production_order: selectedOrder.value },
    })
    const rows: Array<{
      movement_type: string
      quantity: string
      stage_execution: number | null
      stage_name?: string
      material: number
      material_code: string
      unit: string
    }> = Array.isArray(data) ? data : []
    const grouped = new Map<string, StageIssue>()
    for (const movement of rows) {
      if (!movement.stage_execution) continue
      if (movement.movement_type !== 'issue' && movement.movement_type !== 'return') continue
      const quantity =
        movement.movement_type === 'issue' ? Number(movement.quantity) : -Number(movement.quantity)
      const key = `${movement.stage_execution}:${movement.material}`
      const existing = grouped.get(key)
      if (existing) {
        existing.quantity += quantity
      } else {
        grouped.set(key, {
          key,
          stage: movement.stage_name || '—',
          code: movement.material_code,
          unit: movement.unit,
          quantity,
        })
      }
    }
    stageIssues.value = [...grouped.values()].filter((row) => Math.abs(row.quantity) > 0)
  } catch (error) {
    stageIssues.value = []
    console.error('Failed to load stage material issues:', error)
  }
}

const saveStage = async (stage: Stage) => {
  const draft = stageDraft[stage.id]
  if (!draft) return
  savingStage.value = stage.id
  try {
    const payload: Record<string, unknown> = {
      status: draft.status,
      actual_start: draft.actual_start ? toApiDate(draft.actual_start) : null,
      actual_end: draft.actual_end ? toApiDate(draft.actual_end) : null,
    }
    const { data } = await axios.patch(`${API}/production-order-stages/${stage.id}/`, payload)
    Object.assign(stage, data)
    stageDraft[stage.id] = {
      status: data.status,
      actual_start: toLocalInput(data.actual_start),
      actual_end: toLocalInput(data.actual_end),
    }
    toast.success(t('executionPage.stageSaved'))
  } catch (error) {
    console.error('Failed to update stage:', error)
    toast.error(t('executionPage.stageSaveFailed'))
  } finally {
    savingStage.value = null
  }
}

const approveStage = async (stage: Stage) => {
  try {
    await axios.post(`${API}/production-order-stages/${stage.id}/approve/`)
    toast.success(t('executionPage.stageApproved'))
    await loadStages()
  } catch (error) {
    console.error('Failed to approve stage:', error)
    toast.error(t('executionPage.stageApproveFailed'))
  }
}

const loadLogs = async () => {
  logsLoading.value = true
  try {
    const { data } = await axios.get(`${API}/production-logs/`)
    logs.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Failed to load production logs:', error)
  } finally {
    logsLoading.value = false
  }
}

const submitLog = async () => {
  logError.value = ''
  if (!logForm.shift || !logForm.production_line) {
    logError.value = t('executionPage.requiredFields')
    return
  }
  if (!logForm.quantity_good && !logForm.quantity_scrapped && !logForm.quantity_reworked) {
    logError.value = t('executionPage.quantityRequired')
    return
  }
  savingLog.value = true
  try {
    await axios.post(`${API}/production-logs/`, {
      date: logForm.date,
      shift: logForm.shift,
      production_line: logForm.production_line,
      production_order: logForm.production_order || null,
      quantity_good: logForm.quantity_good || 0,
      quantity_scrapped: logForm.quantity_scrapped || 0,
      quantity_reworked: logForm.quantity_reworked || 0,
      notes: logForm.notes,
    })
    logForm.quantity_good = 0
    logForm.quantity_scrapped = 0
    logForm.quantity_reworked = 0
    logForm.notes = ''
    toast.success(t('executionPage.logSaved'))
    await Promise.all([loadLogs(), loadStages()])
  } catch (error: any) {
    logError.value = error?.response?.data
      ? Object.values(error.response.data).flat().join(' ')
      : t('executionPage.logSaveFailed')
    console.error('Failed to save production log:', error)
  } finally {
    savingLog.value = false
  }
}

const loadDowntime = async () => {
  downtimeLoading.value = true
  try {
    const { data } = await axios.get(`${API}/downtime-events/`)
    downtimes.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Failed to load downtime events:', error)
  } finally {
    downtimeLoading.value = false
  }
}

const submitDowntime = async () => {
  downtimeError.value = ''
  if (!downtimeForm.production_line || !downtimeForm.started_at) {
    downtimeError.value = t('executionPage.requiredFields')
    return
  }
  savingDowntime.value = true
  try {
    await axios.post(`${API}/downtime-events/`, {
      production_line: downtimeForm.production_line,
      production_order: downtimeForm.production_order || null,
      reason: downtimeForm.reason,
      started_at: toApiDate(downtimeForm.started_at),
      ended_at: downtimeForm.ended_at ? toApiDate(downtimeForm.ended_at) : null,
      notes: downtimeForm.notes,
    })
    downtimeForm.started_at = ''
    downtimeForm.ended_at = ''
    downtimeForm.notes = ''
    toast.success(t('executionPage.downtimeSaved'))
    await loadDowntime()
  } catch (error: any) {
    downtimeError.value = error?.response?.data
      ? Object.values(error.response.data).flat().join(' ')
      : t('executionPage.downtimeSaveFailed')
    console.error('Failed to save downtime:', error)
  } finally {
    savingDowntime.value = false
  }
}

watch(selectedOrder, async () => {
  await Promise.all([loadRequirements(), loadStageIssues()])
})

onMounted(async () => {
  await loadReference()
  await Promise.all([
    loadStages(),
    loadLogs(),
    loadDowntime(),
    loadRequirements(),
    loadStageIssues(),
  ])
})
</script>
