<template>
  <section class="space-y-4">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold text-fg">{{ t('machines.title') }}</h1>
        <p class="text-sm text-fg-muted">{{ t('machines.subtitle') }}</p>
      </div>
      <div class="flex items-center gap-2">
        <Button variant="secondary" size="sm" :loading="loading" @click="load">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          {{ t('machines.refresh') }}
        </Button>
        <Button v-if="canManage" size="sm" @click="openCreate">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('machines.add') }}
        </Button>
      </div>
    </header>

    <LiveLineBoard />

    <div class="grid gap-3 rounded-card border border-line bg-surface p-3 sm:grid-cols-3">
      <Input v-model="filters.search" type="search" :placeholder="t('machines.searchPlaceholder')">
        <template #prefix><Search class="size-4" aria-hidden="true" /></template>
      </Input>
      <select v-model="filters.level" :class="controlClasses" :aria-label="t('machines.filters.level')">
        <option value="">{{ t('machines.filters.allLevels') }}</option>
        <option v-for="value in LEVELS" :key="value" :value="value">
          {{ t(`machines.levels.${value}`) }}
        </option>
      </select>
      <select v-model="filters.active" :class="controlClasses" :aria-label="t('machines.filters.status')">
        <option value="">{{ t('machines.filters.all') }}</option>
        <option value="true">{{ t('machines.status.active') }}</option>
        <option value="false">{{ t('machines.status.inactive') }}</option>
      </select>
    </div>

    <div
      v-if="failed"
      class="flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      role="alert"
    >
      <p class="flex items-center gap-2">
        <AlertCircle class="size-4 shrink-0" aria-hidden="true" />
        {{ t('machines.loadFailed') }}
      </p>
      <Button variant="secondary" size="sm" @click="load">
        {{ t('actions.retry') }}
      </Button>
    </div>

    <div class="overflow-hidden rounded-card border border-line bg-surface">
      <div class="overflow-x-auto">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th class="px-3 py-2.5 font-semibold">{{ t('machines.columns.code') }}</th>
              <th class="px-3 py-2.5 font-semibold">{{ t('machines.columns.name') }}</th>
              <th class="hidden px-3 py-2.5 font-semibold md:table-cell">{{ t('machines.columns.workCenter') }}</th>
              <th class="hidden px-3 py-2.5 font-semibold lg:table-cell">{{ t('machines.columns.category') }}</th>
              <th class="px-3 py-2.5 font-semibold">{{ t('machines.columns.level') }}</th>
              <th class="hidden px-3 py-2.5 font-semibold xl:table-cell">{{ t('machines.columns.protocol') }}</th>
              <th class="hidden px-3 py-2.5 font-semibold sm:table-cell">{{ t('machines.live.title') }}</th>
              <th class="px-3 py-2.5 font-semibold">{{ t('machines.columns.status') }}</th>
              <th class="px-3 py-2.5 text-end font-semibold">{{ t('machines.columns.actions') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="machine in items" :key="machine.id" class="border-t border-line">
              <td class="px-3 py-2.5 font-mono text-xs text-fg-muted">{{ machine.code }}</td>
              <td class="px-3 py-2.5">
                <LocalizedText :en="machine.name" :ar="machine.name_ar" :show-missing="false" />
              </td>
              <td class="hidden px-3 py-2.5 md:table-cell">{{ machine.work_center_name || '—' }}</td>
              <td class="hidden px-3 py-2.5 lg:table-cell">
                {{ t(`machines.categories.${machine.category}`) }}
              </td>
              <td class="px-3 py-2.5"><MachineLevelBadge :level="machine.automation_level" /></td>
              <td class="hidden px-3 py-2.5 xl:table-cell">
                {{ t(`machines.protocols.${machine.protocol}`) }}
              </td>
              <td class="hidden px-3 py-2.5 sm:table-cell">
                <Badge :tone="LIVE_TONES[liveStatus(machine)]" dot>
                  {{ t(`machines.live.status.${liveStatus(machine)}`) }}
                </Badge>
              </td>
              <td class="px-3 py-2.5">
                <Badge :tone="machine.is_active ? 'success' : 'neutral'">
                  {{ machine.is_active ? t('machines.status.active') : t('machines.status.inactive') }}
                </Badge>
              </td>
              <td class="px-3 py-2.5">
                <div class="flex items-center justify-end gap-1">
                  <IconButton :label="t('machines.actions.state')" size="sm" @click="openState(machine)">
                    <History class="size-4" aria-hidden="true" />
                  </IconButton>
                  <IconButton :label="t('machines.actions.changeLevel')" size="sm" @click="openLevel(machine)">
                    <Gauge class="size-4" aria-hidden="true" />
                  </IconButton>
                  <template v-if="canManage">
                    <IconButton :label="t('machines.actions.edit')" size="sm" @click="openEdit(machine)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton :label="t('machines.actions.delete')" size="sm" @click="remove(machine)">
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </template>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="loading" class="p-3">
        <SkeletonRows :rows="4" :cols="4" />
      </div>

      <EmptyState
        v-else-if="items.length === 0"
        :icon="Cog"
        :title="hasFilters ? t('machines.emptyMatch') : t('machines.emptyTitle')"
        :description="hasFilters ? '' : t('machines.emptyHint')"
      />

      <Pagination
        :page="page"
        :page-size="pageSize"
        :total="total"
        @update:page="setPage"
        @update:page-size="setPageSize"
      />
    </div>

    <MachineFormPopup v-model:visible="formVisible" :machine="selected" @saved="load" />
    <MachineLevelDialog v-model:visible="levelVisible" :machine="selected" @changed="load" />
    <MachineStatePanel
      v-model:visible="stateVisible"
      :machine="selected"
      :can-manage="canManage"
    />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  AlertCircle, Cog, Gauge, History, Pencil, Plus, RefreshCw, Search, Trash2,
} from '@lucide/vue'
import Input from '@/ui/Input.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import Pagination from '@/ui/Pagination.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { controlClasses } from '@/ui/field'
import { usePaginatedList } from '@/composables/usePaginatedList'
import { confirmAction } from '@/composables/useConfirm'
import { toast } from '@/composables/useToast'
import { useUserStore } from '@/stores/user'
import { MACHINES_URL, type MachineRow } from '@/stores/useMachines'
import MachineLevelBadge from '@/components/MachineLevelBadge.vue'
import MachineFormPopup from '@/components/MachineFormPopup.vue'
import MachineLevelDialog from '@/components/MachineLevelDialog.vue'
import MachineStatePanel from '@/components/MachineStatePanel.vue'
import LiveLineBoard from '@/components/LiveLineBoard.vue'

const { t } = useI18n()
const userStore = useUserStore()

const LEVELS = ['L0', 'L1', 'L2', 'L3', 'L4']

const canManage = computed(() =>
  ['Admin', 'Production Manager'].includes(userStore.user?.role ?? ''),
)

type LiveStatus = 'running' | 'silent' | 'stopped' | 'manual'
const LIVE_TONES: Record<LiveStatus, 'success' | 'warning' | 'danger' | 'neutral'> = {
  running: 'success',
  silent: 'warning',
  stopped: 'danger',
  manual: 'neutral',
}

function liveStatus(machine: MachineRow): LiveStatus {
  if (!['L2', 'L3', 'L4'].includes(machine.automation_level)) return 'manual'
  if ((machine.open_downtime_count ?? 0) > 0) return 'stopped'
  if (!machine.last_heartbeat_at) return 'manual'
  const age = (Date.now() - new Date(machine.last_heartbeat_at).getTime()) / 1000
  return age > (machine.heartbeat_timeout_s ?? 300) ? 'silent' : 'running'
}

const filters = ref({ search: '', level: '', active: '' })
const hasFilters = computed(() =>
  Boolean(filters.value.search || filters.value.level || filters.value.active),
)

const list = usePaginatedList<MachineRow>(
  MACHINES_URL,
  () => ({
    search: filters.value.search.trim() || undefined,
    automation_level: filters.value.level || undefined,
    is_active: filters.value.active || undefined,
  }),
  { pageSize: 25 },
)

const items = list.items
const total = list.total
const page = list.page
const pageSize = list.pageSize
const loading = list.loading
const failed = list.failed
const setPage = (value: number) => list.setPage(value)
const setPageSize = (value: number) => list.setPageSize(value)
const load = () => list.load()

const formVisible = ref(false)
const levelVisible = ref(false)
const stateVisible = ref(false)
const selected = ref<MachineRow | null>(null)

function openCreate() {
  selected.value = null
  formVisible.value = true
}

function openEdit(machine: MachineRow) {
  selected.value = machine
  formVisible.value = true
}

function openLevel(machine: MachineRow) {
  selected.value = machine
  levelVisible.value = true
}

function openState(machine: MachineRow) {
  selected.value = machine
  stateVisible.value = true
}

async function remove(machine: MachineRow) {
  const confirmed = await confirmAction({
    title: t('machines.deleteTitle'),
    message: t('machines.deleteMessage'),
    tone: 'danger',
  })
  if (!confirmed) return
  try {
    await axios.delete(`${MACHINES_URL}${machine.id}/`)
    toast.success(t('machines.deleted'))
    await load()
  } catch {
    toast.error(t('machines.deleteFailed'))
  }
}

onMounted(() => { void load() })
</script>
