<template>
  <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
    <div class="rounded-card border border-line bg-surface p-3">
      <p class="text-xs text-fg-subtle">{{ t('machines.live.total') }}</p>
      <p class="text-lg font-semibold text-fg">{{ summary?.total ?? '—' }}</p>
    </div>
    <div class="rounded-card border border-line bg-surface p-3">
      <p class="text-xs text-fg-subtle">{{ t('machines.live.integrated') }}</p>
      <p class="text-lg font-semibold text-fg">{{ summary?.integrated ?? '—' }}</p>
    </div>
    <div class="rounded-card border border-line bg-surface p-3">
      <p class="text-xs text-fg-subtle">{{ t('machines.live.silent') }}</p>
      <p class="text-lg font-semibold" :class="(summary?.silent ?? 0) > 0 ? 'text-warning' : 'text-fg'">
        {{ summary?.silent ?? '—' }}
      </p>
    </div>
    <div class="rounded-card border border-line bg-surface p-3">
      <p class="text-xs text-fg-subtle">{{ t('machines.live.downtime') }}</p>
      <p class="text-lg font-semibold" :class="(summary?.with_open_downtime ?? 0) > 0 ? 'text-danger' : 'text-fg'">
        {{ summary?.with_open_downtime ?? '—' }}
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { MACHINES_URL } from '@/stores/useMachines'

interface FleetSummary {
  total: number
  integrated: number
  silent: number
  with_open_downtime: number
  by_level: Record<string, number>
}

const { t } = useI18n()
const summary = ref<FleetSummary | null>(null)
let timer: ReturnType<typeof setInterval> | null = null

async function load() {
  try {
    const { data } = await axios.get<FleetSummary>(`${MACHINES_URL}summary/`)
    summary.value = data
  } catch {
    // The board simply keeps the last known values.
  }
}

onMounted(() => {
  void load()
  timer = setInterval(load, 15000)
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>
