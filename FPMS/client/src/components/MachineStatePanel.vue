<template>
  <Popup
    :visible="visible"
    :title="t('machines.state.title')"
    size="lg"
    @update:visible="emit('update:visible', $event)"
  >
    <div v-if="machine" class="grid gap-5">
      <div class="grid gap-2 sm:grid-cols-3">
        <div class="rounded-card border border-line p-3">
          <p class="text-xs text-fg-subtle">{{ t('machines.state.currentLevel') }}</p>
          <MachineLevelBadge :level="machine.automation_level" />
        </div>
        <div class="rounded-card border border-line p-3 sm:col-span-2">
          <p class="text-xs text-fg-subtle">{{ t('machines.state.lastChange') }}</p>
          <p v-if="state?.last_level_change" class="text-sm text-fg">
            {{ state.last_level_change.from_level }} → {{ state.last_level_change.to_level }}
            · {{ formatDateTime(state.last_level_change.changed_at) }}
            <span class="text-fg-muted">
              ({{ state.last_level_change.changed_by || '—' }})
            </span>
          </p>
          <p v-else class="text-sm text-fg-muted">{{ t('machines.state.noChange') }}</p>
        </div>
      </div>

      <section>
        <h3 class="mb-2 text-sm font-semibold text-fg">{{ t('machines.state.stages') }}</h3>
        <div
          v-if="allStages.length"
          class="grid max-h-56 gap-1 overflow-y-auto rounded-card border border-line p-3 sm:grid-cols-2"
        >
          <label v-for="stage in allStages" :key="stage.id" class="flex items-center gap-2 text-sm text-fg">
            <input
              v-model="selectedStageIds"
              type="checkbox"
              :value="stage.id"
              class="size-4 accent-[var(--color-accent)]"
            />
            {{ stage.name }}
          </label>
        </div>
        <p v-else class="text-sm text-fg-muted">{{ t('machines.state.noStages') }}</p>
        <Button
          v-if="canManage"
          class="mt-2"
          size="sm"
          :loading="binding"
          @click="saveBinding"
        >
          {{ t('machines.state.saveBinding') }}
        </Button>
      </section>

      <section>
        <h3 class="mb-2 text-sm font-semibold text-fg">{{ t('machines.state.history') }}</h3>
        <div v-if="history.length" class="overflow-x-auto rounded-card border border-line">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs text-fg-muted">
              <tr>
                <th class="px-3 py-2 font-semibold">{{ t('machines.columns.level') }}</th>
                <th class="px-3 py-2 font-semibold">{{ t('machines.levelDialog.reason') }}</th>
                <th class="px-3 py-2 font-semibold">{{ t('machines.state.by') }}</th>
                <th class="px-3 py-2 font-semibold">{{ t('machines.state.lastChange') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="change in history" :key="change.id" class="border-t border-line">
                <td class="px-3 py-2">
                  <MachineLevelBadge :level="change.from_level" />
                  <span class="mx-1 text-fg-subtle">→</span>
                  <MachineLevelBadge :level="change.to_level" />
                </td>
                <td class="px-3 py-2">{{ change.reason || '—' }}</td>
                <td class="px-3 py-2">{{ change.changed_by_name || '—' }}</td>
                <td class="px-3 py-2 tabular">{{ formatDateTime(change.changed_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="text-sm text-fg-muted">{{ t('machines.state.noChange') }}</p>
      </section>
    </div>
  </Popup>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import MachineLevelBadge from '@/components/MachineLevelBadge.vue'
import { toast } from '@/composables/useToast'
import { useFormatters } from '@/composables/useFormatters'
import {
  STAGES_URL,
  useMachinesStore,
  type MachineLevelChange,
  type MachineRow,
  type MachineState,
} from '@/stores/useMachines'

const props = defineProps<{
  visible: boolean
  machine?: MachineRow | null
  canManage?: boolean
}>()
const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const { t } = useI18n()
const { dateTime: formatDateTime } = useFormatters()
const store = useMachinesStore()

interface StageRow {
  id: number
  name: string
}

const state = ref<MachineState | null>(null)
const history = ref<MachineLevelChange[]>([])
const allStages = ref<StageRow[]>([])
const selectedStageIds = ref<number[]>([])
const binding = ref(false)

async function load() {
  if (!props.machine) return
  try {
    const [stateData, historyData, stagesResponse] = await Promise.all([
      store.fetchState(props.machine.id),
      store.fetchHistory(props.machine.id),
      axios.get(STAGES_URL),
    ])
    state.value = stateData
    history.value = historyData
    const stages = Array.isArray(stagesResponse.data)
      ? stagesResponse.data
      : (stagesResponse.data.results ?? [])
    allStages.value = stages.map((stage: StageRow) => ({
      id: stage.id,
      name: stage.name,
    }))
    selectedStageIds.value = stateData.stages.map((stage) => stage.id)
  } catch {
    state.value = null
    history.value = []
  }
}

watch(() => props.visible, (open) => { if (open) void load() })

async function saveBinding() {
  if (!props.machine) return
  binding.value = true
  try {
    await store.bindStages(props.machine.id, selectedStageIds.value)
    toast.success(t('machines.bound'))
    await load()
  } catch {
    toast.error(t('machines.bindFailed'))
  } finally {
    binding.value = false
  }
}
</script>
