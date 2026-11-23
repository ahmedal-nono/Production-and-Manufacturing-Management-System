<template>
  <div>
    <PageHeader
      :eyebrow="today"
      :title="greetingLine"
      :description="t('dashboard.description')"
    >
      <template #actions>
        <Button variant="secondary" :loading="loading" @click="load">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          {{ t('dashboard.refresh') }}
        </Button>
      </template>
    </PageHeader>

    <!-- Load failure -->
    <div
      v-if="error"
      role="alert"
      class="mb-5 flex flex-col gap-3 rounded-card border border-danger/25 bg-danger-soft p-4 sm:flex-row sm:items-center sm:justify-between"
    >
      <div class="flex items-start gap-3">
        <TriangleAlert class="mt-0.5 size-5 shrink-0 text-danger" aria-hidden="true" />
        <div>
          <p class="text-sm font-semibold text-danger">{{ t('dashboard.dataUnavailable') }}</p>
          <p class="mt-0.5 text-sm text-danger/90">{{ error }}</p>
        </div>
      </div>
      <Button variant="secondary" size="sm" @click="load">{{ t('dashboard.tryAgain') }}</Button>
    </div>

    <!-- KPIs -->
    <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <template v-if="loading">
        <Skeleton v-for="i in 4" :key="i" variant="card" />
      </template>
      <template v-else>
        <StatCard
          :label="t('dashboard.metrics.totalOrders')"
          :value="totalOrders"
          :hint="t('dashboard.metrics.lines', { count: lines.length }, lines.length)"
          :icon="Package"
        />
        <StatCard
          :label="t('dashboard.metrics.completed')"
          :value="completedOrders"
          :hint="t('dashboard.metrics.completionRate', { rate: completionRate })"
          :icon="CircleCheck"
          tone="success"
        />
        <StatCard
          :label="t('dashboard.metrics.inProgress')"
          :value="inProgressOrders"
          :hint="t('dashboard.metrics.running')"
          :icon="Activity"
          tone="info"
        />
        <StatCard
          :label="t('dashboard.metrics.delayed')"
          :value="delayedOrders"
          :hint="
            delayedOrders ? t('dashboard.metrics.pastEnd') : t('dashboard.metrics.nothingOverdue')
          "
          :icon="TriangleAlert"
          :tone="delayedOrders ? 'danger' : 'neutral'"
        />
      </template>
    </div>

    <div class="mt-4 grid items-start gap-4 xl:grid-cols-3">
      <!-- Production lines -->
      <Card
        class="xl:col-span-2"
        padding="none"
        :title="t('dashboard.lines.title')"
        :subtitle="t('dashboard.lines.subtitle')"
      >
        <div v-if="loading" class="p-4 sm:p-5">
          <Skeleton variant="table" :rows="4" />
        </div>

        <div v-else-if="!lines.length" class="px-4 py-12 text-center sm:px-5">
          <Factory class="mx-auto size-9 text-fg-subtle" aria-hidden="true" />
          <p class="mt-3 text-sm font-medium text-fg">{{ t('dashboard.lines.emptyTitle') }}</p>
          <p class="mt-1 text-sm text-fg-muted">{{ t('dashboard.lines.emptyHint') }}</p>
        </div>

        <template v-else>
          <!-- Desktop table -->
          <div class="hidden overflow-x-auto md:block">
            <table class="w-full min-w-[560px] text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th class="px-4 py-3 text-start font-semibold sm:px-5">
                    {{ t('dashboard.lines.line') }}
                  </th>
                  <th class="px-3 py-3 text-start font-semibold">{{ t('dashboard.lines.orders') }}</th>
                  <th class="px-3 py-3 text-start font-semibold">
                    {{ t('dashboard.lines.completed') }}
                  </th>
                  <th class="px-3 py-3 text-start font-semibold">
                    {{ t('dashboard.lines.completion') }}
                  </th>
                  <th class="px-3 py-3 text-start font-semibold">
                    {{ t('dashboard.lines.delayed') }}
                  </th>
                  <th class="px-3 py-3 text-start font-semibold sm:pe-5">
                    {{ t('dashboard.lines.avgDuration') }}
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-for="line in lines" :key="line.production_line" class="hover:bg-surface-hover">
                  <td class="max-w-[220px] px-4 py-3 font-medium sm:px-5">
                    <span class="block truncate">{{ line.production_line }}</span>
                  </td>
                  <td class="tabular px-3 py-3 text-fg-muted">{{ line.total_orders }}</td>
                  <td class="tabular px-3 py-3 text-fg-muted">{{ line.completed_orders }}</td>
                  <td class="px-3 py-3">
                    <div class="flex items-center gap-2">
                      <div class="h-1.5 w-20 overflow-hidden rounded-full bg-surface-muted">
                        <div
                          class="h-full rounded-full bg-success"
                          :style="{ width: `${clampPercent(line.completion_rate)}%` }"
                        />
                      </div>
                      <span class="tabular text-xs text-fg-muted">
                        {{ clampPercent(line.completion_rate) }}%
                      </span>
                    </div>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="line.delayed_orders ? 'danger' : 'success'" dot>
                      {{
                        line.delayed_orders
                          ? t('dashboard.lines.delayedCount', { count: line.delayed_orders })
                          : t('dashboard.lines.onTrack')
                      }}
                    </Badge>
                  </td>
                  <td class="tabular px-3 py-3 text-fg-muted sm:pe-5">
                    {{ formatDuration(line.average_duration) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile cards -->
          <ul class="divide-y divide-line md:hidden">
            <li v-for="line in lines" :key="line.production_line" class="p-4">
              <div class="flex items-start justify-between gap-3">
                <p class="min-w-0 flex-1 truncate text-sm font-semibold text-fg">
                  {{ line.production_line }}
                </p>
                <Badge :tone="line.delayed_orders ? 'danger' : 'success'" dot>
                  {{
                    line.delayed_orders
                      ? t('dashboard.lines.delayedCount', { count: line.delayed_orders })
                      : t('dashboard.lines.onTrack')
                  }}
                </Badge>
              </div>
              <dl class="mt-3 grid grid-cols-3 gap-2 text-sm">
                <div>
                  <dt class="text-xs text-fg-subtle">{{ t('dashboard.lines.orders') }}</dt>
                  <dd class="tabular mt-0.5 font-medium">{{ line.total_orders }}</dd>
                </div>
                <div>
                  <dt class="text-xs text-fg-subtle">{{ t('dashboard.lines.completed') }}</dt>
                  <dd class="tabular mt-0.5 font-medium">{{ line.completed_orders }}</dd>
                </div>
                <div>
                  <dt class="text-xs text-fg-subtle">{{ t('dashboard.lines.completion') }}</dt>
                  <dd class="tabular mt-0.5 font-medium">
                    {{ clampPercent(line.completion_rate) }}%
                  </dd>
                </div>
              </dl>
              <div class="mt-3 h-1.5 overflow-hidden rounded-full bg-surface-muted">
                <div
                  class="h-full rounded-full bg-success"
                  :style="{ width: `${clampPercent(line.completion_rate)}%` }"
                />
              </div>
            </li>
          </ul>
        </template>
      </Card>

      <div class="space-y-4">
        <!-- Order pipeline -->
        <Card :title="t('dashboard.pipeline.title')" :subtitle="t('dashboard.pipeline.subtitle')">
          <div v-if="loading" class="space-y-3">
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
          </div>

          <div v-else-if="!statusRows.length" class="py-6 text-center text-sm text-fg-muted">
            {{ t('dashboard.pipeline.empty') }}
          </div>

          <template v-else>
            <div
              class="relative mx-auto mb-5 h-40 w-40"
              role="img"
              :aria-label="statusChartLabel"
            >
              <Doughnut :key="`status-${locale}`" :data="statusChartData" :options="doughnutOptions" />
            </div>

            <ul class="space-y-4">
              <li v-for="row in statusRows" :key="row.status">
                <div class="flex items-center justify-between gap-3 text-sm">
                  <span class="flex items-center gap-2 font-medium text-fg">
                    <span :class="['size-2 rounded-full', row.dot]" aria-hidden="true" />
                    {{ row.label }}
                  </span>
                  <span class="tabular text-fg-muted">{{ row.count }}</span>
                </div>
                <div class="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-muted">
                  <div :class="['h-full rounded-full', row.bar]" :style="{ width: `${row.percent}%` }" />
                </div>
              </li>
            </ul>
          </template>
        </Card>

        <!-- Needs attention -->
        <Card :title="t('dashboard.attention.title')" :subtitle="t('dashboard.attention.subtitle')">
          <div v-if="loading" class="space-y-3">
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
          </div>

          <div
            v-else-if="!attentionLines.length"
            class="flex items-start gap-3 rounded-control bg-success-soft p-3"
          >
            <CircleCheck class="mt-0.5 size-5 shrink-0 text-success" aria-hidden="true" />
            <p class="text-sm text-success">{{ t('dashboard.attention.none') }}</p>
          </div>

          <ul v-else class="space-y-2">
            <li
              v-for="line in attentionLines"
              :key="line.production_line"
              class="flex items-center justify-between gap-3 rounded-control border border-line px-3 py-2.5"
            >
              <span class="min-w-0 flex-1 truncate text-sm font-medium text-fg">
                {{ line.production_line }}
              </span>
              <Badge tone="danger">
                {{ t('dashboard.lines.delayedCount', { count: line.delayed_orders }) }}
              </Badge>
            </li>
          </ul>
        </Card>
      </div>
    </div>

    <!-- Completion by line -->
    <Card
      v-if="loading || lines.length"
      class="mt-4"
      :title="t('dashboard.completion.title')"
      :subtitle="t('dashboard.completion.subtitle')"
    >
      <div v-if="loading" class="py-4">
        <Skeleton variant="text" :rows="4" />
      </div>
      <div v-else class="relative h-64 sm:h-72" role="img" :aria-label="lineChartLabel">
        <Bar :key="`lines-${locale}`" :data="lineChartData" :options="lineChartOptions" />
      </div>
    </Card>

    <!-- Quick actions -->
    <section v-if="quickActions.length" class="mt-6">
      <h2 class="mb-3 text-sm font-semibold tracking-wide text-fg-muted uppercase">
        {{ t('dashboard.quickActions') }}
      </h2>
      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <RouterLink
          v-for="action in quickActions"
          :key="action.name"
          :to="{ name: action.name }"
          class="group flex min-h-20 items-center gap-3 rounded-card border border-line bg-surface p-4 shadow-card transition-colors hover:border-line-strong hover:bg-surface-hover"
        >
          <span class="grid size-10 shrink-0 place-items-center rounded-control bg-accent-soft text-accent">
            <component :is="navIcon(action.icon)" class="size-5" aria-hidden="true" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block truncate text-sm font-semibold text-fg">{{ t(action.label) }}</span>
            <span class="block text-xs text-fg-subtle">{{ t('dashboard.openModule') }}</span>
          </span>
          <ArrowRight
            class="size-4 shrink-0 text-fg-subtle transition-transform group-hover:translate-x-0.5 rtl:-scale-x-100"
            aria-hidden="true"
          />
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  Activity,
  ArrowRight,
  CircleCheck,
  Factory,
  Package,
  RefreshCw,
  TriangleAlert,
} from '@lucide/vue'
import PageHeader from '@/layouts/PageHeader.vue'
import Button from '@/ui/Button.vue'
import Card from '@/ui/Card.vue'
import StatCard from '@/ui/StatCard.vue'
import Badge from '@/ui/Badge.vue'
import Skeleton from '@/ui/Skeleton.vue'
import { navIcon } from '@/ui/icons'
import { Bar, Doughnut } from 'vue-chartjs'
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
  type ChartData,
  type ChartOptions,
} from 'chart.js'
import { useTheme } from '@/composables/useTheme'
import { formatDate } from '@/composables/useFormatters'
import { baseApiUrl } from '@/api'
import { useUserStore } from '@/stores/user'
import { navItemsForRole } from '@/router/navigation'
import { enumLabel } from '@/i18n/helpers'

interface LinePerformance {
  production_line: string
  total_orders: number
  completed_orders: number
  completion_rate: number
  average_duration: string | number | null
  delayed_orders: number
}

interface OrderStatus {
  status: string
  count: number
  total_quantity: number | null
}

const { t, locale } = useI18n()
const userStore = useUserStore()

const loading = ref(true)
const error = ref('')
const lines = ref<LinePerformance[]>([])
const statuses = ref<OrderStatus[]>([])

const firstName = computed(() => {
  const name = userStore.user?.full_name?.trim()
  if (!name) return ''
  return name.split(/\s+/)[0] || name
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return t('dashboard.greetingMorning')
  if (hour < 18) return t('dashboard.greetingAfternoon')
  return t('dashboard.greetingEvening')
})

const greetingLine = computed(() =>
  firstName.value ? t('dashboard.greetingLine', { name: firstName.value }) : greeting.value,
)

const today = computed(() =>
  formatDate(new Date(), { weekday: 'long', day: 'numeric', month: 'long' }),
)

const totalOrders = computed(() =>
  lines.value.reduce((sum, line) => sum + (line.total_orders || 0), 0),
)

const completedOrders = computed(() =>
  lines.value.reduce((sum, line) => sum + (line.completed_orders || 0), 0),
)

const delayedOrders = computed(() =>
  lines.value.reduce((sum, line) => sum + (line.delayed_orders || 0), 0),
)

const completionRate = computed(() => {
  if (!totalOrders.value) return 0
  return Math.round((completedOrders.value / totalOrders.value) * 100)
})

const inProgressOrders = computed(() => {
  const match = statuses.value.find((row) => normalizeStatus(row.status) === 'in progress')
  return match?.count ?? 0
})

const attentionLines = computed(() =>
  lines.value
    .filter((line) => (line.delayed_orders || 0) > 0)
    .sort((a, b) => b.delayed_orders - a.delayed_orders),
)

const quickActions = computed(() =>
  navItemsForRole(userStore.user?.role).filter((item) => item.name !== 'dashboard').slice(0, 4),
)

const statusRows = computed(() => {
  const total = statuses.value.reduce((sum, row) => sum + (row.count || 0), 0)
  return statuses.value
    .map((row) => {
      const key = normalizeStatus(row.status)
      return {
        status: row.status || 'Unknown',
        label: row.status ? enumLabel('orderStatus', row.status) : t('common.unknown'),
        count: row.count || 0,
        percent: total ? Math.max(2, Math.round(((row.count || 0) / total) * 100)) : 0,
        ...statusStyle(key),
      }
    })
    .sort((a, b) => b.count - a.count)
})

function normalizeStatus(status: string): string {
  return (status || '').trim().toLowerCase()
}

/* ── Charts ───────────────────────────────────────────────────────────── */

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const { isDark } = useTheme()
const isRtl = computed(() => locale.value === 'ar')

watchEffect(() => {
  ChartJS.defaults.font.family = isRtl.value
    ? "'IBM Plex Sans Arabic', 'Inter Variable', Inter, system-ui, sans-serif"
    : "'Inter Variable', Inter, system-ui, sans-serif"
})

function cssColor(name: string, fallback: string): string {
  if (typeof window === 'undefined') return fallback
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return value || fallback
}

const palette = computed(() => {
  // Reading the theme flag keeps the palette in sync after a theme switch.
  void isDark.value
  return {
    success: cssColor('--success', '#047857'),
    accent: cssColor('--accent', '#c2410c'),
    danger: cssColor('--danger', '#b91c1c'),
    info: cssColor('--info', '#0369a1'),
    subtle: cssColor('--fg-subtle', '#64748b'),
    muted: cssColor('--fg-muted', '#475569'),
    fg: cssColor('--fg', '#0f172a'),
    surface: cssColor('--surface', '#ffffff'),
    line: cssColor('--line', '#e2e8f0'),
  }
})

function statusChartColor(status: string): string {
  if (status.includes('complete')) return palette.value.success
  if (status.includes('progress')) return palette.value.info
  if (status.includes('cancel')) return palette.value.danger
  return palette.value.subtle
}

const tooltipTheme = computed(() => ({
  backgroundColor: palette.value.surface,
  titleColor: palette.value.fg,
  bodyColor: palette.value.muted,
  borderColor: palette.value.line,
  borderWidth: 1,
  padding: 10,
  cornerRadius: 8,
  rtl: isRtl.value,
}))

const statusChartData = computed<ChartData<'doughnut'>>(() => ({
  labels: statusRows.value.map((row) => row.label),
  datasets: [
    {
      data: statusRows.value.map((row) => row.count),
      backgroundColor: statusRows.value.map((row) =>
        statusChartColor(normalizeStatus(row.status)),
      ),
      borderWidth: 0,
      hoverOffset: 4,
    },
  ],
}))

const doughnutOptions = computed<ChartOptions<'doughnut'>>(() => ({
  responsive: true,
  maintainAspectRatio: false,
  rtl: isRtl.value,
  cutout: '68%',
  plugins: {
    legend: { display: false, rtl: isRtl.value },
    tooltip: {
      ...tooltipTheme.value,
      displayColors: false,
      callbacks: {
        label: (context) => `${context.label}: ${context.parsed}`,
      },
    },
  },
}))

const statusChartLabel = computed(() => {
  const total = statuses.value.reduce((sum, row) => sum + (row.count || 0), 0)
  const parts = statusRows.value.map((row) => `${row.label}: ${row.count}`)
  return t('dashboard.pipeline.aria', { count: total, details: parts.join('، ') })
})

const lineChartData = computed<ChartData<'bar'>>(() => ({
  labels: lines.value.map((line) => line.production_line),
  datasets: [
    {
      label: t('dashboard.chart.completed'),
      data: lines.value.map((line) => line.completed_orders || 0),
      backgroundColor: palette.value.success,
      borderRadius: 4,
    },
    {
      label: t('dashboard.chart.open'),
      data: lines.value.map((line) =>
        Math.max(0, (line.total_orders || 0) - (line.completed_orders || 0)),
      ),
      backgroundColor: palette.value.accent,
      borderRadius: 4,
    },
  ],
}))

const lineChartOptions = computed<ChartOptions<'bar'>>(() => ({
  indexAxis: 'y',
  responsive: true,
  maintainAspectRatio: false,
  rtl: isRtl.value,
  scales: {
    x: {
      stacked: true,
      beginAtZero: true,
      ticks: { color: palette.value.muted, precision: 0 },
      grid: { color: palette.value.line },
      border: { display: false },
    },
    y: {
      stacked: true,
      reverse: isRtl.value,
      ticks: { color: palette.value.muted },
      grid: { display: false },
    },
  },
  plugins: {
    legend: {
      position: 'bottom',
      rtl: isRtl.value,
      labels: {
        color: palette.value.muted,
        usePointStyle: true,
        pointStyle: 'circle',
        boxWidth: 8,
        boxHeight: 8,
        padding: 16,
      },
    },
    tooltip: { ...tooltipTheme.value, displayColors: true },
  },
}))

const lineChartLabel = computed(() => {
  const parts = lines.value.map(
    (line) =>
      `${line.production_line}: ${line.completed_orders || 0} / ${line.total_orders || 0} ${t('dashboard.chart.completed')}`,
  )
  return t('dashboard.completion.aria', { details: parts.join('، ') })
})

function statusStyle(status: string): { dot: string; bar: string } {
  if (status.includes('complete')) return { dot: 'bg-success', bar: 'bg-success' }
  if (status.includes('progress')) return { dot: 'bg-info', bar: 'bg-info' }
  if (status.includes('cancel')) return { dot: 'bg-danger', bar: 'bg-danger' }
  return { dot: 'bg-fg-subtle', bar: 'bg-fg-subtle' }
}

function clampPercent(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.min(100, Math.max(0, Math.round(value)))
}

function formatDuration(value: string | number | null): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'number') {
    const minutes = Math.round(value / 60)
    return humanMinutes(minutes)
  }

  const match = String(value).match(/^(?:(\d+)\s+)?(\d+):(\d+):(\d+(?:\.\d+)?)$/)
  if (!match) return String(value)

  const days = Number(match[1] ?? 0)
  const hours = Number(match[2] ?? 0)
  const minutes = Number(match[3] ?? 0)
  return humanMinutes(days * 1440 + hours * 60 + minutes)
}

function humanMinutes(totalMinutes: number): string {
  if (!Number.isFinite(totalMinutes) || totalMinutes <= 0) return t('dashboard.units.minutes', { count: 0 })
  const days = Math.floor(totalMinutes / 1440)
  const hours = Math.floor((totalMinutes % 1440) / 60)
  const minutes = totalMinutes % 60

  if (days > 0) return t('dashboard.units.days', { count: days }) + ' ' + t('dashboard.units.hours', { count: hours })
  if (hours > 0)
    return t('dashboard.units.hours', { count: hours }) + ' ' + t('dashboard.units.minutes', { count: minutes })
  return t('dashboard.units.minutes', { count: minutes })
}

async function load() {
  loading.value = true
  error.value = ''

  const [performanceResult, statusResult] = await Promise.allSettled([
    axios.get<LinePerformance[]>(`${baseApiUrl}/reports/production/performance/`),
    axios.get<OrderStatus[]>(`${baseApiUrl}/reports/orders/status/`),
  ])

  if (performanceResult.status === 'fulfilled') {
    lines.value = Array.isArray(performanceResult.value.data) ? performanceResult.value.data : []
  }

  if (statusResult.status === 'fulfilled') {
    statuses.value = Array.isArray(statusResult.value.data) ? statusResult.value.data : []
  }

  if (performanceResult.status === 'rejected' && statusResult.status === 'rejected') {
    error.value = t('dashboard.chartError')
  }

  loading.value = false
}

onMounted(load)
</script>
