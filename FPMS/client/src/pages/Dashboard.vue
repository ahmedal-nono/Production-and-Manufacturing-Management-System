<template>
  <div>
    <PageHeader
      :eyebrow="today"
      :title="`${greeting}, ${firstName}`"
      description="Here is what is happening across production right now."
    >
      <template #actions>
        <Button variant="secondary" :loading="loading" @click="load">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          Refresh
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
          <p class="text-sm font-semibold text-danger">Dashboard data unavailable</p>
          <p class="mt-0.5 text-sm text-danger/90">{{ error }}</p>
        </div>
      </div>
      <Button variant="secondary" size="sm" @click="load">Try again</Button>
    </div>

    <!-- KPIs -->
    <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <template v-if="loading">
        <Skeleton v-for="i in 4" :key="i" variant="card" />
      </template>
      <template v-else>
        <StatCard
          label="Total orders"
          :value="totalOrders"
          :hint="`${lines.length} production ${lines.length === 1 ? 'line' : 'lines'}`"
          :icon="Package"
        />
        <StatCard
          label="Completed"
          :value="completedOrders"
          :hint="`${completionRate}% completion rate`"
          :icon="CircleCheck"
          tone="success"
        />
        <StatCard
          label="In progress"
          :value="inProgressOrders"
          hint="Orders currently running"
          :icon="Activity"
          tone="info"
        />
        <StatCard
          label="Delayed"
          :value="delayedOrders"
          :hint="delayedOrders ? 'Past the planned end date' : 'Nothing overdue'"
          :icon="TriangleAlert"
          :tone="delayedOrders ? 'danger' : 'neutral'"
        />
      </template>
    </div>

    <div class="mt-4 grid items-start gap-4 xl:grid-cols-3">
      <!-- Production lines -->
      <Card class="xl:col-span-2" padding="none" title="Production lines" subtitle="Orders, completion and delays per line">
        <div v-if="loading" class="p-4 sm:p-5">
          <Skeleton variant="table" :rows="4" />
        </div>

        <div v-else-if="!lines.length" class="px-4 py-12 text-center sm:px-5">
          <Factory class="mx-auto size-9 text-fg-subtle" aria-hidden="true" />
          <p class="mt-3 text-sm font-medium text-fg">No production lines yet</p>
          <p class="mt-1 text-sm text-fg-muted">Lines appear here once production is configured.</p>
        </div>

        <template v-else>
          <!-- Desktop table -->
          <div class="hidden overflow-x-auto md:block">
            <table class="w-full min-w-[560px] text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th class="px-4 py-3 font-semibold sm:px-5">Line</th>
                  <th class="px-3 py-3 font-semibold">Orders</th>
                  <th class="px-3 py-3 font-semibold">Completed</th>
                  <th class="px-3 py-3 font-semibold">Completion</th>
                  <th class="px-3 py-3 font-semibold">Delayed</th>
                  <th class="px-3 py-3 font-semibold sm:pr-5">Avg duration</th>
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
                      {{ line.delayed_orders ? `${line.delayed_orders} delayed` : 'On track' }}
                    </Badge>
                  </td>
                  <td class="tabular px-3 py-3 text-fg-muted sm:pr-5">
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
                  {{ line.delayed_orders ? `${line.delayed_orders} delayed` : 'On track' }}
                </Badge>
              </div>
              <dl class="mt-3 grid grid-cols-3 gap-2 text-sm">
                <div>
                  <dt class="text-xs text-fg-subtle">Orders</dt>
                  <dd class="tabular mt-0.5 font-medium">{{ line.total_orders }}</dd>
                </div>
                <div>
                  <dt class="text-xs text-fg-subtle">Completed</dt>
                  <dd class="tabular mt-0.5 font-medium">{{ line.completed_orders }}</dd>
                </div>
                <div>
                  <dt class="text-xs text-fg-subtle">Completion</dt>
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
        <Card title="Order pipeline" subtitle="Orders by current status">
          <div v-if="loading" class="space-y-3">
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
          </div>

          <div v-else-if="!statusRows.length" class="py-6 text-center text-sm text-fg-muted">
            No orders recorded yet.
          </div>

          <template v-else>
            <div
              class="relative mx-auto mb-5 h-40 w-40"
              role="img"
              :aria-label="statusChartLabel"
            >
              <Doughnut :data="statusChartData" :options="doughnutOptions" />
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
        <Card title="Needs attention" subtitle="Delayed orders by line">
          <div v-if="loading" class="space-y-3">
            <Skeleton variant="text" :rows="2" />
            <Skeleton variant="text" :rows="2" />
          </div>

          <div
            v-else-if="!attentionLines.length"
            class="flex items-start gap-3 rounded-control bg-success-soft p-3"
          >
            <CircleCheck class="mt-0.5 size-5 shrink-0 text-success" aria-hidden="true" />
            <p class="text-sm text-success">No delayed orders on any production line.</p>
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
              <Badge tone="danger">{{ line.delayed_orders }} delayed</Badge>
            </li>
          </ul>
        </Card>
      </div>
    </div>

    <!-- Completion by line -->
    <Card
      v-if="loading || lines.length"
      class="mt-4"
      title="Completion by line"
      subtitle="Completed orders against everything still open"
    >
      <div v-if="loading" class="py-4">
        <Skeleton variant="text" :rows="4" />
      </div>
      <div v-else class="relative h-64 sm:h-72" role="img" :aria-label="lineChartLabel">
        <Bar :data="lineChartData" :options="lineChartOptions" />
      </div>
    </Card>

    <!-- Quick actions -->
    <section v-if="quickActions.length" class="mt-6">
      <h2 class="mb-3 text-sm font-semibold tracking-wide text-fg-muted uppercase">Quick actions</h2>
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
            <span class="block truncate text-sm font-semibold text-fg">{{ action.label }}</span>
            <span class="block text-xs text-fg-subtle">Open module</span>
          </span>
          <ArrowRight
            class="size-4 shrink-0 text-fg-subtle transition-transform group-hover:translate-x-0.5"
            aria-hidden="true"
          />
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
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
import { baseApiUrl } from '@/api'
import { useUserStore } from '@/stores/user'
import { navItemsForRole } from '@/router/navigation'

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

const userStore = useUserStore()

const loading = ref(true)
const error = ref('')
const lines = ref<LinePerformance[]>([])
const statuses = ref<OrderStatus[]>([])

const firstName = computed(() => {
  const name = userStore.user?.full_name?.trim()
  if (!name) return 'there'
  return name.split(/\s+/)[0] || name
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
})

const today = new Intl.DateTimeFormat(undefined, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
}).format(new Date())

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
        label: row.status || 'Unknown',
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
ChartJS.defaults.font.family = 'Inter Variable, Inter, system-ui, sans-serif'

const { isDark } = useTheme()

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
  cutout: '68%',
  plugins: {
    legend: { display: false },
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
  return `Orders by status, ${total} in total. ${parts.join(', ')}.`
})

const lineChartData = computed<ChartData<'bar'>>(() => ({
  labels: lines.value.map((line) => line.production_line),
  datasets: [
    {
      label: 'Completed',
      data: lines.value.map((line) => line.completed_orders || 0),
      backgroundColor: palette.value.success,
      borderRadius: 4,
    },
    {
      label: 'Open',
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
      ticks: { color: palette.value.muted },
      grid: { display: false },
    },
  },
  plugins: {
    legend: {
      position: 'bottom',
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
      `${line.production_line}: ${line.completed_orders || 0} of ${line.total_orders || 0} completed`,
  )
  return `Order completion by production line. ${parts.join('; ')}.`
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
  if (!Number.isFinite(totalMinutes) || totalMinutes <= 0) return '0m'
  const days = Math.floor(totalMinutes / 1440)
  const hours = Math.floor((totalMinutes % 1440) / 60)
  const minutes = totalMinutes % 60

  if (days > 0) return `${days}d ${hours}h`
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m`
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
    error.value = 'We could not reach the reporting service. Check your connection and retry.'
  }

  loading.value = false
}

onMounted(load)
</script>
