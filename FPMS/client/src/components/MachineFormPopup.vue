<template>
  <Popup
    :visible="visible"
    :title="machine ? t('machines.edit') : t('machines.add')"
    size="lg"
    @update:visible="emit('update:visible', $event)"
  >
    <form id="machine-form" class="grid gap-4 sm:grid-cols-2" @submit.prevent="submit">
      <Input
        v-model="form.code"
        :label="t('machines.form.code')"
        :error="errors.code?.[0]"
        required
        :maxlength="32"
      />
      <Input
        v-model="form.name"
        :label="t('machines.form.name')"
        :error="errors.name?.[0]"
        required
      />
      <Input
        v-model="form.name_ar"
        :label="t('machines.form.nameAr')"
        dir="rtl"
        :error="errors.name_ar?.[0]"
      />
      <Field :label="t('machines.form.workCenter')" html-for="machine-work-center" :error="errors.work_center?.[0]">
        <select
          id="machine-work-center"
          v-model="form.work_center"
          :class="controlClasses"
          required
        >
          <option :value="null" disabled>—</option>
          <option v-for="center in workCenters" :key="center.id" :value="center.id">
            {{ center.name }}
          </option>
        </select>
      </Field>

      <Field :label="t('machines.form.category')" html-for="machine-category">
        <select id="machine-category" v-model="form.category" :class="controlClasses">
          <option v-for="value in CATEGORIES" :key="value" :value="value">
            {{ t(`machines.categories.${value}`) }}
          </option>
        </select>
      </Field>
      <Field :label="t('machines.form.protocol')" html-for="machine-protocol">
        <select id="machine-protocol" v-model="form.protocol" :class="controlClasses">
          <option v-for="value in PROTOCOLS" :key="value" :value="value">
            {{ t(`machines.protocols.${value}`) }}
          </option>
        </select>
      </Field>

      <Input
        v-model="form.heartbeat_timeout_s"
        :label="t('machines.form.heartbeat')"
        type="number"
        :error="errors.heartbeat_timeout_s?.[0]"
      />

      <div class="grid gap-2 sm:col-span-2">
        <label class="flex items-center gap-2 text-sm text-fg">
          <input v-model="form.supervisor_approval_required" type="checkbox" class="size-4 accent-[var(--color-accent)]" />
          {{ t('machines.form.supervisorApproval') }}
        </label>
        <label class="flex items-center gap-2 text-sm text-fg">
          <input v-model="form.quality_gate_required" type="checkbox" class="size-4 accent-[var(--color-accent)]" />
          {{ t('machines.form.qualityGate') }}
        </label>
        <label class="flex items-center gap-2 text-sm text-fg">
          <input v-model="form.countersign_quality" type="checkbox" class="size-4 accent-[var(--color-accent)]" />
          {{ t('machines.form.countersign') }}
        </label>
        <label class="flex items-center gap-2 text-sm text-fg">
          <input v-model="form.is_active" type="checkbox" class="size-4 accent-[var(--color-accent)]" />
          {{ t('machines.form.active') }}
        </label>
      </div>

      <Field :label="t('machines.form.notes')" html-for="machine-notes" class="sm:col-span-2">
        <textarea id="machine-notes" v-model="form.notes" :class="textareaClasses" rows="3" />
      </Field>
    </form>

    <template #footer>
      <div class="flex items-center justify-end gap-2">
        <Button variant="secondary" @click="emit('update:visible', false)">
          {{ t('actions.cancel') }}
        </Button>
        <Button type="submit" form="machine-form" :loading="saving">
          {{ t('actions.save') }}
        </Button>
      </div>
    </template>
  </Popup>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import Popup from '@/components/popup.vue'
import Input from '@/ui/Input.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import { controlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import {
  MACHINES_URL,
  WORK_CENTERS_URL,
  type MachineRow,
} from '@/stores/useMachines'

const props = defineProps<{ visible: boolean; machine?: MachineRow | null }>()
const emit = defineEmits<{
  'update:visible': [value: boolean]
  saved: []
}>()

const { t } = useI18n()

const CATEGORIES = [
  'mill', 'mixer', 'pellet', 'cooler', 'bagging', 'sewing', 'boiler',
  'pump', 'filter', 'ro', 'uv', 'ozone', 'blower', 'filler', 'capper',
  'labeler', 'palletizer', 'compressor', 'other',
]
const PROTOCOLS = ['manual', 'terminal', 'opcua', 'modbus', 'mqtt', 'plc', 'other']

interface WorkCenterRow {
  id: number
  name: string
}

const form = reactive({
  code: '',
  name: '',
  name_ar: '',
  work_center: null as number | null,
  category: 'other',
  protocol: 'manual',
  heartbeat_timeout_s: '300',
  supervisor_approval_required: true,
  quality_gate_required: false,
  countersign_quality: true,
  is_active: true,
  notes: '',
})

const workCenters = ref<WorkCenterRow[]>([])
const centersLoaded = ref(false)
const errors = ref<Record<string, string[]>>({})
const saving = ref(false)

interface MachineFormSource extends Partial<MachineRow> {
  heartbeat_timeout_s?: number
  supervisor_approval_required?: boolean
  quality_gate_required?: boolean
  countersign_quality?: boolean
  notes?: string
}

function fill(machine: MachineFormSource) {
  form.code = String(machine.code ?? '')
  form.name = String(machine.name ?? '')
  form.name_ar = String(machine.name_ar ?? '')
  form.work_center = machine.work_center ? Number(machine.work_center) : null
  form.category = String(machine.category ?? 'other')
  form.protocol = String(machine.protocol ?? 'manual')
  form.heartbeat_timeout_s = String(machine.heartbeat_timeout_s ?? 300)
  form.supervisor_approval_required = Boolean(machine.supervisor_approval_required ?? true)
  form.quality_gate_required = Boolean(machine.quality_gate_required ?? false)
  form.countersign_quality = Boolean(machine.countersign_quality ?? true)
  form.is_active = Boolean(machine.is_active ?? true)
  form.notes = String(machine.notes ?? '')
}

function reset() {
  form.code = ''
  form.name = ''
  form.name_ar = ''
  form.work_center = workCenters.value[0]?.id ?? null
  form.category = 'other'
  form.protocol = 'manual'
  form.heartbeat_timeout_s = '300'
  form.supervisor_approval_required = true
  form.quality_gate_required = false
  form.countersign_quality = true
  form.is_active = true
  form.notes = ''
}

async function loadWorkCenters() {
  if (centersLoaded.value) return
  try {
    const { data } = await axios.get(WORK_CENTERS_URL)
    workCenters.value = Array.isArray(data) ? data : (data.results ?? [])
    centersLoaded.value = true
  } catch {
    workCenters.value = []
  }
}

watch(
  () => props.visible,
  async (open) => {
    if (!open) return
    errors.value = {}
    await loadWorkCenters()
    if (props.machine) {
      try {
        const { data } = await axios.get(`${MACHINES_URL}${props.machine.id}/`)
        fill(data)
      } catch {
        fill(props.machine)
      }
    } else {
      reset()
    }
  },
)

async function submit() {
  errors.value = {}
  if (!form.work_center) {
    errors.value = { work_center: [t('machines.form.workCenter')] }
    return
  }
  saving.value = true
  const payload = {
    ...form,
    heartbeat_timeout_s: Number(form.heartbeat_timeout_s) || 300,
  }
  try {
    if (props.machine) {
      await axios.patch(`${MACHINES_URL}${props.machine.id}/`, payload)
    } else {
      await axios.post(MACHINES_URL, payload)
    }
    toast.success(t('machines.saved'))
    emit('update:visible', false)
    emit('saved')
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.data) {
      errors.value = error.response.data as Record<string, string[]>
    }
    toast.error(t('machines.saveFailed'))
  } finally {
    saving.value = false
  }
}
</script>
