<template>
  <Popup
    :visible="visible"
    :title="t('machines.levelDialog.title')"
    size="sm"
    @update:visible="emit('update:visible', $event)"
  >
    <div class="grid gap-4">
      <p class="text-sm text-fg-muted">
        {{ machine?.code }} - {{ machine?.name }}
      </p>
      <Field :label="t('machines.levelDialog.level')" html-for="machine-level">
        <select id="machine-level" v-model="level" :class="controlClasses">
          <option v-for="value in LEVELS" :key="value" :value="value">
            {{ t(`machines.levels.${value}`) }}
          </option>
        </select>
      </Field>
      <p class="rounded-card bg-surface-muted p-3 text-xs text-fg-muted">
        {{ t(`machines.levelDescriptions.${level}`) }}
      </p>
      <Field :label="t('machines.levelDialog.reason')" html-for="machine-level-reason">
        <textarea
          id="machine-level-reason"
          v-model="reason"
          :class="textareaClasses"
          rows="2"
          :placeholder="t('machines.levelDialog.reasonPlaceholder')"
        />
      </Field>
      <p class="rounded-card bg-warning-soft p-3 text-xs text-warning">
        {{ t('machines.levelDialog.warning') }}
      </p>
    </div>

    <template #footer>
      <div class="flex items-center justify-end gap-2">
        <Button variant="secondary" @click="emit('update:visible', false)">
          {{ t('actions.cancel') }}
        </Button>
        <Button :loading="saving" @click="submit">
          {{ t('machines.levelDialog.confirm') }}
        </Button>
      </div>
    </template>
  </Popup>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import Popup from '@/components/popup.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import { controlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { useMachinesStore, type MachineRow } from '@/stores/useMachines'

const props = defineProps<{ visible: boolean; machine?: MachineRow | null }>()
const emit = defineEmits<{
  'update:visible': [value: boolean]
  changed: []
}>()

const { t } = useI18n()
const store = useMachinesStore()

const LEVELS = ['L0', 'L1', 'L2', 'L3', 'L4']
const level = ref('L0')
const reason = ref('')
const saving = ref(false)

watch(
  () => props.visible,
  (open) => {
    if (!open || !props.machine) return
    level.value = props.machine.automation_level
    reason.value = ''
  },
)

async function submit() {
  if (!props.machine) return
  saving.value = true
  try {
    const data = await store.setLevel(props.machine.id, level.value, reason.value)
    if (data?.to_level) {
      toast.success(t('machines.levelChanged'))
      emit('changed')
    } else {
      toast.info(t('machines.levelUnchanged'))
    }
    emit('update:visible', false)
  } catch {
    toast.error(t('machines.levelFailed'))
  } finally {
    saving.value = false
  }
}
</script>
