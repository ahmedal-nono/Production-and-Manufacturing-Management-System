<template>
  <Popup :title="t('jobCards.updateTitle')" size="sm" :visible="visible" @update:visible="emit('close')">
    <div class="rounded-card border border-line bg-surface-muted/60 p-4">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <p class="font-mono text-xs text-fg-subtle">JC-{{ jobCard.id }}</p>
          <p class="mt-0.5 truncate text-sm font-semibold text-fg">
          <LocalizedText :en="jobCard.task_name" :ar="jobCard.task_name_ar" />
        </p>
        </div>
        <Badge :tone="statusTone(jobCard.status)" dot>
          {{ enumLabel('jobCardStatus', jobCard.status) }}
        </Badge>
      </div>
    </div>

    <div class="mt-4">
      <Field
        :label="t('jobCards.newStatus')"
        html-for="job-card-new-status"
        :hint="t('jobCards.newStatusHint')"
      >
        <select id="job-card-new-status" v-model="newStatus" :class="controlClasses">
          <option v-for="status in statusOptions" :key="status.value" :value="status.value">
            {{ status.label }}
          </option>
        </select>
      </Field>
    </div>

    <p
      v-if="errorMessage"
      class="mt-4 flex items-start gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger"
      role="alert"
    >
      <AlertCircle class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <span>{{ errorMessage }}</span>
    </p>

    <template #footer>
      <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Button variant="secondary" :disabled="isLoading" @click="emit('close')">
          {{ t('jobCards.cancel') }}
        </Button>
        <Button :loading="isLoading" :disabled="newStatus === jobCard.status" @click="updateStatus">
          {{ t('jobCards.updateStatus') }}
        </Button>
      </div>
    </template>
  </Popup>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { AlertCircle } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import notificationStore from '@/stores/notificationStore'
import { baseApiUrl } from '@/api'
import { enumLabel } from '@/i18n/helpers'

const { t } = useI18n()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface JobCardForStatus {
  id: number
  task_name: string
  task_name_ar?: string
  status: string
  required_tools?: string
  required_materials?: string
  assigned_to?: number | null
  work_order?: {
    id: number
    name: string
    name_ar?: string
    quantity_required?: number
    due_date?: string | null
    priority?: string
    work_instruction?: number
    production_line?: number | null
  } | null
}

const API_BASE_URL = baseApiUrl

const props = defineProps<{
  jobCard: JobCardForStatus
  visible: boolean
}>()

const emit = defineEmits(['close', 'status-updated'])

const statusOptions = ['Not Started', 'In Progress', 'Completed'].map((value) => ({
  value,
  label: enumLabel('jobCardStatus', value),
}))
const newStatus = ref(props.jobCard.status)
const isLoading = ref(false)
const errorMessage = ref('')

const statusTone = (status: string): BadgeTone => {
  switch (status) {
    case 'Completed':
      return 'success'
    case 'In Progress':
      return 'info'
    case 'On Hold':
      return 'warning'
    case 'Cancelled':
      return 'danger'
    default:
      return 'neutral'
  }
}

const updateStatus = async () => {
  if (newStatus.value === props.jobCard.status) return

  isLoading.value = true
  errorMessage.value = ''

  try {
    // `work_order` is a read-only nested serializer: sending it back makes DRF
    // raise on nested writes, so only the writable fields are patched.
    const payload = {
      status: newStatus.value,
      task_name: props.jobCard.task_name,
      required_tools: props.jobCard.required_tools ?? '',
      required_materials: props.jobCard.required_materials ?? '',
      assigned_to: props.jobCard.assigned_to ?? null,
    }

    const { data } = await axios.patch(`${API_BASE_URL}/job_cards/${props.jobCard.id}/`, payload, {
      headers: { 'Content-Type': 'application/json' },
    })

    emit('status-updated', data)
    emit('close')
    toast.success(
      t('jobCards.updated'),
      t('jobCards.updatedMessage', {
        id: props.jobCard.id,
        status: enumLabel('jobCardStatus', newStatus.value),
      }),
    )
  } catch (error: any) {
    console.error('Error updating job card status:', error)
    const data = error?.response?.data
    errorMessage.value =
      (typeof data === 'object' && data
        ? Object.entries(data)
            .map(
              ([field, messages]) =>
                `${field}: ${Array.isArray(messages) ? messages.join(', ') : String(messages)}`,
            )
            .join(' ')
        : '') || t('jobCards.updateFailed')
    notificationStore.addNotification(t('jobCards.updateFailedNotification'), 'error', 'manager')
  } finally {
    isLoading.value = false
  }
}
</script>
