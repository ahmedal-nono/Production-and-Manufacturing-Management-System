<template>
  <section class="space-y-4">
    <div class="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
      <div
        v-if="lines.length > 0"
        class="grid gap-4 sm:grid-cols-2 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto] xl:items-end"
      >
        <Field :label="t('capacity.filters.line')" html-for="capacity-line">
          <select id="capacity-line" v-model="selectedLine" :class="controlClasses">
            <option v-for="line in lines" :key="line.id" :value="line.id">
              {{ pickLocalized(line.line_name, line.line_name_ar) }}
            </option>
          </select>
        </Field>

        <Field :label="t('capacity.filters.from')" html-for="capacity-from">
          <input id="capacity-from" v-model="fromDate" type="date" :class="controlClasses" />
        </Field>

        <Field :label="t('capacity.filters.to')" html-for="capacity-to">
          <input id="capacity-to" v-model="toDate" type="date" :class="controlClasses" />
        </Field>

        <Button variant="secondary" :loading="loading" :disabled="!selectedLine" @click="loadCapacity">
          {{ t('actions.refresh') }}
        </Button>
      </div>
      <p v-else class="text-sm text-fg-muted">{{ t('capacity.states.emptyLines') }}</p>
      <p v-if="lines.length > 0" class="mt-3 text-xs text-fg-subtle">{{ t('capacity.hint') }}</p>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
      <button type="button" class="ms-2 font-semibold underline" @click="loadCapacity">
        {{ t('capacity.states.retry') }}
      </button>
    </p>

    <div v-if="data" class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('capacity.summary.plannedHours') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold text-fg">
          {{ formatNumber(data.summary.planned_hours) }}
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('capacity.summary.availableHours') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold text-fg">
          {{ formatNumber(data.summary.available_hours) }}
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('capacity.summary.load') }}</p>
        <p class="tabular mt-1 flex items-center gap-2 text-2xl font-semibold" :class="loadTextTone(data.summary.load_percent)">
          {{ formatNumber(data.summary.load_percent) }}%
          <Badge v-if="data.summary.load_percent > 100" tone="danger" dot>
            {{ t('capacity.overloaded') }}
          </Badge>
        </p>
      </article>
      <article class="rounded-card border border-line bg-surface p-4 shadow-card">
        <p class="text-xs text-fg-subtle">{{ t('capacity.summary.overloaded') }}</p>
        <p class="tabular mt-1 text-2xl font-semibold" :class="data.summary.overloaded_shifts ? 'text-danger' : 'text-fg'">
          {{ formatNumber(data.summary.overloaded_shifts, { maximumFractionDigits: 0 }) }}
        </p>
      </article>
    </div>

    <p v-if="loading" class="rounded-card border border-line bg-surface p-6 text-sm text-fg-muted">
      {{ t('capacity.states.loading') }}
    </p>

    <div
      v-else-if="data && data.days.length"
      class="grid gap-3 lg:grid-cols-2 2xl:grid-cols-3"
    >
      <article
        v-for="day in data.days"
        :key="day.date"
        class="rounded-card border bg-surface p-4 shadow-card"
        :class="day.overloaded ? 'border-danger/40' : 'border-line'"
      >
        <header class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="text-sm font-semibold text-fg">
            {{ formatDay(`${day.date}T12:00:00`, { weekday: 'short', day: 'numeric', month: 'short' }) }}
          </h3>
          <div class="flex items-center gap-2">
            <span class="tabular text-xs text-fg-muted">
              {{ t('capacity.day.load') }}: {{ formatNumber(day.load_percent) }}%
            </span>
            <Badge v-if="day.overloaded" tone="danger" dot>{{ t('capacity.overloaded') }}</Badge>
          </div>
        </header>

        <ul class="mt-3 space-y-3">
          <li v-for="shift in day.shifts" :key="shift.shift">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="min-w-0">
                <p class="truncate text-sm font-medium text-fg">
                  {{ pickLocalized(shift.name, shift.name_ar) }}
                </p>
                <p class="tabular text-xs text-fg-subtle">
                  {{ shortTime(shift.start_time) }} – {{ shortTime(shift.end_time) }}
                  <span class="mx-1 text-line">•</span>
                  {{ t('capacity.shift.stages', { count: shift.stage_count }) }}
                </p>
              </div>
              <div class="text-end">
                <p class="tabular text-sm font-semibold" :class="loadTextTone(shift.load_percent)">
                  {{ formatNumber(shift.load_percent) }}%
                </p>
                <p class="tabular text-xs text-fg-subtle">
                  {{ t('capacity.shift.hours', {
                    planned: formatNumber(roundHours(shift.planned_minutes)),
                    available: formatNumber(roundHours(shift.duration_minutes)),
                  }) }}
                </p>
              </div>
            </div>
            <div class="mt-2 h-2 w-full overflow-hidden rounded-full bg-surface-muted">
              <div
                class="h-full rounded-full transition-[width]"
                :class="loadBarTone(shift.load_percent)"
                :style="{ width: `${Math.min(shift.load_percent, 100)}%` }"
              />
            </div>
          </li>
        </ul>
      </article>
    </div>

    <p
      v-else-if="!loading && data"
      class="rounded-card border border-dashed border-line bg-surface-muted/40 p-6 text-center text-sm text-fg-muted"
    >
      {{ data.shifts.length === 0 ? t('capacity.states.noShifts') : t('capacity.states.noLoad') }}
    </p>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import { controlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

interface Line {
  id: number
  line_name: string
  line_name_ar?: string
}

interface ShiftRow {
  shift: number
  name: string
  name_ar?: string
  start_time: string
  end_time: string
  duration_minutes: number
  planned_minutes: number
  capacity_units: number
  planned_units: number
  load_percent: number
  overloaded: boolean
  stage_count: number
}

interface DayRow {
  date: string
  available_minutes: number
  planned_minutes: number
  load_percent: number
  overloaded: boolean
  shifts: ShiftRow[]
}

interface CapacityResponse {
  production_line: number
  production_line_name: string
  production_line_name_ar?: string
  units_per_hour: number
  capacity_limit: number
  from: string
  to: string
  shifts: {
    id: number
    name: string
    name_ar?: string
    start_time: string
    end_time: string
    duration_minutes: number
  }[]
  days: DayRow[]
  summary: {
    available_minutes: number
    planned_minutes: number
    available_hours: number
    planned_hours: number
    load_percent: number
    overloaded_shifts: number
  }
}

const { t } = useI18n()
const { number: formatNumber, date: formatDay } = useFormatters()

const API = baseApiUrl

const isoDate = (date: Date) => {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 10)
}

const today = new Date()
const inSixDays = new Date(today)
inSixDays.setDate(today.getDate() + 6)

const lines = ref<Line[]>([])
const selectedLine = ref<number | string>('')
const fromDate = ref(isoDate(today))
const toDate = ref(isoDate(inSixDays))
const data = ref<CapacityResponse | null>(null)
const loading = ref(false)
const error = ref('')

const shortTime = (value: string) => value.slice(0, 5)
const roundHours = (minutes: number) => Math.round((minutes / 60) * 10) / 10

const loadBarTone = (load: number) => {
  if (load > 100) return 'bg-danger'
  if (load >= 85) return 'bg-warning'
  if (load > 0) return 'bg-accent'
  return 'bg-line'
}

const loadTextTone = (load: number) => {
  if (load > 100) return 'text-danger'
  if (load >= 85) return 'text-warning'
  return 'text-fg'
}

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
    const { data: rows } = await axios.get(`${API}/production-lines/`)
    lines.value = Array.isArray(rows) ? rows : []
    if (!selectedLine.value && lines.value.length > 0) {
      selectedLine.value = lines.value[0].id
    }
  } catch (value) {
    error.value = errorMessage(value, t('capacity.states.error'))
  }
}

async function loadCapacity() {
  if (!selectedLine.value) return
  if (!fromDate.value || !toDate.value) return
  if (fromDate.value > toDate.value) {
    error.value = t('capacity.states.error')
    data.value = null
    return
  }

  loading.value = true
  error.value = ''
  try {
    const { data: payload } = await axios.get(
      `${API}/production-lines/${selectedLine.value}/capacity/`,
      { params: { from: fromDate.value, to: toDate.value } },
    )
    data.value = payload
  } catch (value) {
    data.value = null
    error.value = errorMessage(value, t('capacity.states.error'))
  } finally {
    loading.value = false
  }
}

watch([selectedLine, fromDate, toDate], loadCapacity)

onMounted(loadLines)
</script>
