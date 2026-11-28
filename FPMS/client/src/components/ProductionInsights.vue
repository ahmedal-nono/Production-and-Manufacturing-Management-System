<template>
  <section class="space-y-4">
    <div class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-[repeat(2,minmax(0,1fr))_auto] xl:items-end">
        <Field :label="t('insights.filters.range')" html-for="insights-range">
          <select id="insights-range" v-model.number="range" :class="controlClasses">
            <option :value="7">{{ t('insights.ranges.7') }}</option>
            <option :value="30">{{ t('insights.ranges.30') }}</option>
            <option :value="90">{{ t('insights.ranges.90') }}</option>
          </select>
        </Field>

        <Field :label="t('insights.filters.line')" html-for="insights-line">
          <select id="insights-line" v-model="selectedLine" :class="controlClasses">
            <option value="">{{ t('insights.filters.allLines') }}</option>
            <option v-for="line in lines" :key="line.id" :value="line.id">
              {{ pickLocalized(line.line_name, line.line_name_ar) }}
            </option>
          </select>
        </Field>

        <Button variant="secondary" :loading="loading" @click="load">
          {{ t('insights.filters.refresh') }}
        </Button>
      </div>
      <p class="mt-3 text-xs text-fg-subtle">{{ t('insights.hint') }}</p>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
    </p>

    <p v-if="loading" class="rounded-card border border-line bg-surface p-6 text-sm text-fg-muted">
      {{ t('insights.loading') }}
    </p>

    <template v-else-if="kpi">
      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <article
          v-for="card in headlineCards"
          :key="card.key"
          class="rounded-card border border-line bg-surface p-4 shadow-card"
        >
          <p class="text-xs text-fg-subtle">{{ card.label }}</p>
          <p class="tabular mt-1 text-2xl font-semibold" :class="card.tone">
            {{ formatNumber(card.value) }}%
          </p>
          <p v-if="card.hint" class="mt-1 text-xs text-fg-subtle">{{ card.hint }}</p>
        </article>
      </div>

      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <article
          v-for="card in secondaryCards"
          :key="card.key"
          class="rounded-card border border-line bg-surface p-4 shadow-card"
        >
          <p class="text-xs text-fg-subtle">{{ card.label }}</p>
          <p class="tabular mt-1 text-xl font-semibold text-fg">{{ card.value }}</p>
        </article>
      </div>

      <div class="rounded-card border border-line bg-surface shadow-card">
        <h2 class="border-b border-line px-4 py-3 text-sm font-semibold text-fg">
          {{ t('insights.table.line') }}
        </h2>

        <p v-if="kpi.lines.length === 0" class="px-4 py-6 text-center text-sm text-fg-muted">
          {{ t('insights.empty') }}
        </p>

        <div v-else class="overflow-x-auto">
          <table class="hidden w-full min-w-[54rem] text-start text-sm sm:table">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('insights.table.line') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.output') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.good') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.scrap') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.oee') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.availability') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('insights.table.downtime') }}</th>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('insights.table.onTime') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="row in kpi.lines" :key="row.production_line">
                <td class="px-4 py-2.5 font-medium text-fg">
                  <LocalizedText :en="row.production_line_name" :ar="row.production_line_name_ar" />
                </td>
                <td class="tabular px-3 py-2.5 text-fg">{{ formatNumber(row.total_output) }}</td>
                <td class="tabular px-3 py-2.5 text-fg">{{ formatNumber(row.good_units) }}</td>
                <td class="tabular px-3 py-2.5" :class="row.scrap_rate > 5 ? 'text-danger' : 'text-fg-muted'">
                  {{ formatNumber(row.scrap_rate) }}%
                </td>
                <td class="tabular px-3 py-2.5">
                  <Badge :tone="oeeTone(row.oee, row.oee_target)">
                    {{ formatNumber(row.oee) }}%
                  </Badge>
                </td>
                <td class="tabular px-3 py-2.5 text-fg-muted">
                  {{ formatNumber(row.availability_planned ?? row.availability) }}%
                </td>
                <td class="tabular px-3 py-2.5 text-fg-muted">
                  {{ t('insights.hours', { value: formatNumber(row.downtime_minutes / 60) }) }}
                </td>
                <td class="tabular px-4 py-2.5 text-fg-muted">
                  {{ formatNumber(row.on_time_delivery) }}%
                </td>
              </tr>
            </tbody>
          </table>

          <ul class="divide-y divide-line sm:hidden">
            <li v-for="row in kpi.lines" :key="row.production_line" class="space-y-2 px-4 py-3">
              <div class="flex items-center justify-between gap-2">
                <p class="font-medium text-fg">
                  <LocalizedText :en="row.production_line_name" :ar="row.production_line_name_ar" />
                </p>
                <Badge :tone="oeeTone(row.oee, row.oee_target)">
                  {{ formatNumber(row.oee) }}%
                </Badge>
              </div>
              <dl class="grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">{{ t('insights.table.output') }}</dt>
                  <dd class="tabular text-fg">{{ formatNumber(row.total_output) }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('insights.table.scrap') }}</dt>
                  <dd class="tabular text-fg">{{ formatNumber(row.scrap_rate) }}%</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('insights.table.availability') }}</dt>
                  <dd class="tabular text-fg">
                    {{ formatNumber(row.availability_planned ?? row.availability) }}%
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('insights.table.downtime') }}</dt>
                  <dd class="tabular text-fg">
                    {{ t('insights.hours', { value: formatNumber(row.downtime_minutes / 60) }) }}
                  </dd>
                </div>
              </dl>
            </li>
          </ul>
        </div>
      </div>

      <div v-if="downtime" class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <h2 class="text-sm font-semibold text-fg">{{ t('insights.downtime.title') }}</h2>
          <p class="tabular text-xs text-fg-subtle">
            {{ t('insights.hours', { value: formatNumber(downtime.total_hours) }) }}
            <span class="mx-1 text-line">•</span>
            {{ t('insights.downtime.events', { count: downtime.event_count }) }}
            <template v-if="downtime.open_events">
              <span class="mx-1 text-line">•</span>
              {{ t('insights.downtime.open', { count: downtime.open_events }) }}
            </template>
          </p>
        </div>

        <p v-if="downtime.reasons.length === 0" class="mt-3 rounded-card border border-dashed border-line bg-surface-muted/40 p-4 text-center text-sm text-fg-muted">
          {{ t('insights.downtime.empty') }}
        </p>

        <ul v-else class="mt-3 space-y-3">
          <li v-for="reason in downtime.reasons" :key="reason.reason">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="text-sm text-fg">{{ enumLabel('downtimeReason', reason.reason) }}</p>
              <p class="tabular text-xs text-fg-muted">
                {{ t('insights.hours', { value: formatNumber(reason.minutes / 60) }) }}
                <span class="mx-1 text-line">•</span>
                {{ formatNumber(reason.share) }}%
              </p>
            </div>
            <div class="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-surface-muted">
              <div class="h-full rounded-full bg-warning" :style="{ width: `${Math.min(reason.share, 100)}%` }" />
            </div>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'

type Tone = 'success' | 'warning' | 'danger' | 'neutral'

interface Line {
  id: number
  line_name: string
  line_name_ar?: string
}

interface KpiMetrics {
  good_units: number
  scrapped_units: number
  reworked_units: number
  total_output: number
  first_pass_yield: number
  scrap_rate: number
  downtime_minutes: number
  run_minutes: number
  planned_minutes: number
  availability: number
  availability_planned: number
  downtime_rate: number
  performance: number
  quality: number
  oee: number
  on_time_delivery: number
}

interface KpiLine extends KpiMetrics {
  production_line: number
  production_line_name: string
  production_line_name_ar?: string
  oee_target: number
  completed_orders: number
  on_time_orders: number
}

interface KpiResponse {
  from: string
  to: string
  days: number
  lines: KpiLine[]
  overall: KpiMetrics & { oee_target?: number }
}

interface DowntimeReason {
  reason: string
  label: string
  minutes: number
  events: number
  share: number
}

interface DowntimeResponse {
  from: string
  to: string
  days: number
  total_minutes: number
  total_hours: number
  event_count: number
  open_events: number
  reasons: DowntimeReason[]
}

const { t } = useI18n()
const { number: formatNumber } = useFormatters()

const API = baseApiUrl

const range = ref(30)
const selectedLine = ref<number | string>('')
const lines = ref<Line[]>([])
const kpi = ref<KpiResponse | null>(null)
const downtime = ref<DowntimeResponse | null>(null)
const loading = ref(false)
const error = ref('')

const oeeTone = (value: number, target?: number): Tone => {
  if (!target) return value >= 60 ? 'success' : value >= 40 ? 'warning' : 'danger'
  if (value >= target) return 'success'
  if (value >= target * 0.8) return 'warning'
  return 'danger'
}

const oeeTextTone = (value: number, target?: number) => {
  const tone = oeeTone(value, target)
  if (tone === 'success') return 'text-success'
  if (tone === 'warning') return 'text-warning'
  if (tone === 'danger') return 'text-danger'
  return 'text-fg'
}

const headlineCards = computed(() => {
  const overall = kpi.value?.overall
  if (!overall) return []
  return [
    {
      key: 'oee',
      label: t('insights.kpi.oee'),
      value: overall.oee,
      tone: kpi.value?.lines.length
        ? oeeTextTone(overall.oee, overall.oee_target)
        : 'text-fg-muted',
      hint: overall.oee_target ? t('insights.kpi.target', { value: overall.oee_target }) : '',
    },
    {
      key: 'availability',
      label: t('insights.kpi.availability'),
      value: overall.availability_planned ?? overall.availability,
      tone: 'text-fg',
      hint: '',
    },
    {
      key: 'performance',
      label: t('insights.kpi.performance'),
      value: overall.performance,
      tone: 'text-fg',
      hint: '',
    },
    {
      key: 'quality',
      label: t('insights.kpi.quality'),
      value: overall.quality,
      tone: 'text-fg',
      hint: '',
    },
  ]
})

const secondaryCards = computed(() => {
  const overall = kpi.value?.overall
  if (!overall) return []
  return [
    {
      key: 'output',
      label: t('insights.kpi.output'),
      value: t('insights.units', { value: formatNumber(overall.total_output) }),
    },
    {
      key: 'good',
      label: t('insights.kpi.good'),
      value: formatNumber(overall.good_units),
    },
    {
      key: 'scrap',
      label: t('insights.kpi.scrap'),
      value: `${formatNumber(overall.scrap_rate)}%`,
    },
    {
      key: 'downtime',
      label: t('insights.kpi.downtime'),
      value: t('insights.hours', { value: formatNumber(overall.downtime_minutes / 60) }),
    },
    {
      key: 'onTime',
      label: t('insights.kpi.onTime'),
      value: `${formatNumber(overall.on_time_delivery)}%`,
    },
  ]
})

const errorMessage = (value: unknown, fallback: string) => {
  const payload = (value as { response?: { data?: unknown } })?.response?.data
  if (payload && typeof payload === 'object') {
    const message = Object.values(payload).flat().join(' ')
    if (message) return message
  }
  return fallback
}

async function loadLines() {
  try {
    const { data } = await axios.get(`${API}/production-lines/`)
    lines.value = Array.isArray(data) ? data : []
  } catch {
    lines.value = []
  }
}

async function load() {
  loading.value = true
  error.value = ''
  const params: Record<string, number> = { days: range.value }
  if (selectedLine.value) {
    params.production_line = Number(selectedLine.value)
  }
  try {
    const [kpiResponse, downtimeResponse] = await Promise.all([
      axios.get(`${API}/reports/production/kpi/`, { params }),
      axios.get(`${API}/reports/downtime/`, { params }),
    ])
    kpi.value = kpiResponse.data
    downtime.value = downtimeResponse.data
  } catch (value) {
    kpi.value = null
    downtime.value = null
    error.value = errorMessage(value, t('insights.error'))
  } finally {
    loading.value = false
  }
}

watch([range, selectedLine], load)

onMounted(async () => {
  await loadLines()
  await load()
})
</script>
