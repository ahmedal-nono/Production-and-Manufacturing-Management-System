<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showWorkinstructionPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkinstructionPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="instruction-search" class="sr-only">{{ t('workInstructions.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="instruction-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('workInstructions.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="instruction-status-filter" class="sr-only">
                {{ t('workInstructions.filterStatus') }}
              </label>
            <select id="instruction-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="">{{ t('workInstructions.allStatuses') }}</option>
              <option value="Not Started">{{ enumLabel('jobCardStatus', 'Not Started') }}</option>
              <option value="In Progress">{{ enumLabel('jobCardStatus', 'In Progress') }}</option>
              <option value="Completed">{{ enumLabel('jobCardStatus', 'Completed') }}</option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="createInstruction">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('workInstructions.new') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="loading">{{ t('workInstructions.loading') }}</template>
          <template v-else>
            {{
              t(
                'workInstructions.showing',
                { shown: filteredInstructions.length, total: workInstructions.length },
                workInstructions.length,
              )
            }}
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('workInstructions.clearFilters') }}
        </Button>
      </div>

      <div
        v-if="listError"
        role="alert"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ listError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchWorkInstructions">
          {{ t('workInstructions.retry') }}
        </Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('workInstructions.columns.instruction') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('workInstructions.columns.status') }}</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                {{ t('workInstructions.columns.tools') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                {{ t('workInstructions.columns.steps') }}
              </th>
              <th
                v-if="canManage"
                scope="col"
                class="px-2 py-2.5 text-end font-semibold xl:px-3"
              >
                {{ t('workInstructions.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="loading" :rows="4" :cols="4" />
            <tr v-else-if="filteredInstructions.length === 0">
              <td :colspan="canManage ? 5 : 4">
                <EmptyState
                  :icon="ClipboardList"
                  :title="
                    hasActiveFilters
                      ? t('workInstructions.emptyMatchTitle')
                      : t('workInstructions.emptyTitle')
                  "
                  :description="
                    hasActiveFilters
                      ? t('workInstructions.emptyMatchHint')
                      : t('workInstructions.emptyHint')
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    {{ t('workInstructions.clearFilters') }}
                  </Button>
                  <Button v-else-if="canManage" size="sm" @click="createInstruction">
                    {{ t('workInstructions.new') }}
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="instruction in filteredInstructions"
                :key="instruction.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="instruction.title" :ar="instruction.title_ar" />
                  </p>
                  <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle">
                    <LocalizedText
                      v-if="instruction.step_description || instruction.step_description_ar"
                      :en="instruction.step_description"
                      :ar="instruction.step_description_ar"
                      :show-missing="false"
                    />
                    <span v-else>{{ t('workInstructions.noDescription') }}</span>
                  </p>
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(instruction.status)" dot>
                    {{ enumLabel('jobCardStatus', instruction.status) }}
                  </Badge>
                </td>
                <td class="hidden max-w-[16rem] px-3 py-3 text-fg-muted lg:table-cell">
                  <p class="truncate">
                    {{ pickLocalized(instruction.tools_required, instruction.tools_required_ar) || '—' }}
                  </p>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{
                    t('workInstructions.stepsCount', { count: stepCount(instruction) }, stepCount(instruction))
                  }}
                </td>
                <td v-if="canManage" class="px-2 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton
                      :label="t('workInstructions.view')"
                      size="sm"
                      @click="viewWorkInstruction(instruction.id)"
                    >
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('workInstructions.edit')"
                      size="sm"
                      @click="editWorkInstruction(instruction.id)"
                    >
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('workInstructions.delete')"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="deleteWorkInstruction(instruction)"
                    >
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- Mobile cards -->
      <div class="mt-3 md:hidden">
        <div v-if="loading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
          >
            <div class="h-4 w-1/2 rounded bg-surface-muted" />
            <div class="mt-2 h-3 w-1/3 rounded bg-surface-muted" />
            <div class="mt-4 h-3 w-2/3 rounded bg-surface-muted" />
          </div>
        </div>

        <EmptyState
          v-else-if="filteredInstructions.length === 0"
          :icon="ClipboardList"
          :title="
            hasActiveFilters ? t('workInstructions.emptyMatchTitle') : t('workInstructions.emptyTitle')
          "
          :description="
            hasActiveFilters ? t('workInstructions.emptyMatchHint') : t('workInstructions.emptyHint')
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            {{ t('workInstructions.clearFilters') }}
          </Button>
          <Button v-else-if="canManage" size="sm" @click="createInstruction">
            {{ t('workInstructions.new') }}
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="instruction in filteredInstructions"
            :key="instruction.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="instruction.title" :ar="instruction.title_ar" />
                </p>
                <p class="mt-0.5 line-clamp-2 text-xs text-fg-subtle">
                  <LocalizedText
                    v-if="instruction.step_description || instruction.step_description_ar"
                    :en="instruction.step_description"
                    :ar="instruction.step_description_ar"
                    :show-missing="false"
                  />
                  <span v-else>{{ t('workInstructions.noDescription') }}</span>
                </p>
              </div>
              <Badge :tone="statusTone(instruction.status)" dot>
                    {{ enumLabel('jobCardStatus', instruction.status) }}
                  </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('workInstructions.columns.steps') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">
                  {{
                    t('workInstructions.stepsCount', { count: stepCount(instruction) }, stepCount(instruction))
                  }}
                </dd>
              </div>
              <div class="min-w-0">
                <dt class="text-fg-subtle">{{ t('workInstructions.details.tools') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ pickLocalized(instruction.tools_required, instruction.tools_required_ar) || '—' }}
                </dd>
              </div>
            </dl>

            <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
              <Button variant="secondary" size="sm" @click="viewWorkInstruction(instruction.id)">
                {{ t('actions.view') }}
              </Button>
              <Button variant="secondary" size="sm" @click="editWorkInstruction(instruction.id)">
                {{ t('actions.edit') }}
              </Button>
              <Button variant="danger" size="sm" @click="deleteWorkInstruction(instruction)">
                {{ t('actions.delete') }}
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create / edit dialog -->
    <Popup
      :title="isEditing ? t('workInstructions.editTitle') : t('workInstructions.createTitle')"
      size="xl"
      :visible="showFormPopup"
      @update:visible="closeForm"
    >
      <form id="instruction-form" class="space-y-5" novalidate @submit.prevent="saveInstruction">
        <div class="grid gap-4 sm:grid-cols-2">
          <BilingualField
            class="sm:col-span-2"
            id="instruction-title"
            v-model="form.title"
            :ar="form.titleAr"
            :label="t('workInstructions.fields.title')"
            required
            :placeholder="t('workInstructions.placeholders.title')"
            :error="errors.title"
          />

          <Field :label="t('workInstructions.fields.status')" html-for="instruction-status" :error="errors.status">
            <select id="instruction-status" v-model="form.status" :class="controlClasses">
              <option value="Not Started">{{ enumLabel('jobCardStatus', 'Not Started') }}</option>
              <option value="In Progress">{{ enumLabel('jobCardStatus', 'In Progress') }}</option>
              <option value="Completed">{{ enumLabel('jobCardStatus', 'Completed') }}</option>
            </select>
          </Field>

          <TranslationTabs
            class="sm:col-span-2"
            id="instruction-description"
            v-model="form.stepDescription"
            :ar="form.stepDescriptionAr"
            :label="t('workInstructions.fields.description')"
            :placeholder="t('workInstructions.placeholders.description')"
            :error="errors.step_description"
            :rows="3"
          />
        </div>

        <section>
          <div class="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h3 class="text-sm font-semibold text-fg">{{ t('workInstructions.sections.steps') }}</h3>
              <p class="mt-0.5 text-xs text-fg-subtle">
                {{ t('workInstructions.sections.stepsHint') }}
              </p>
            </div>
            <Button type="button" variant="secondary" size="sm" @click="addStep">
              <template #icon><Plus class="size-4" aria-hidden="true" /></template>
              {{ t('workInstructions.sections.addStep') }}
            </Button>
          </div>

          <p
            v-if="errors.task_steps"
            role="alert"
            class="mt-3 rounded-control border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger"
          >
            {{ errors.task_steps }}
          </p>

          <ul class="mt-3 grid gap-3">
            <li
              v-for="(step, index) in form.steps"
              :key="index"
              class="rounded-card border border-line bg-surface-muted/40 p-3"
            >
              <div class="flex items-center justify-between gap-2">
                <p class="text-xs font-semibold tracking-wide text-fg-muted uppercase">
                  {{ t('workInstructions.sections.item', { index: index + 1 }) }}
                </p>
                <IconButton
                  :label="t('workInstructions.sections.remove', { index: index + 1 })"
                  size="sm"
                  class="text-danger hover:bg-danger-soft hover:text-danger"
                  @click="removeStep(index)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
              <TranslationTabs
                :id="`instruction-step-${index}`"
                v-model="form.steps[index]"
                :ar="form.stepsAr[index]"
                class="mt-2"
                :label="t('workInstructions.sections.translation')"
                :placeholder="t('workInstructions.placeholders.step')"
                :error="stepError(index)"
                :rows="2"
              />
            </li>
          </ul>
        </section>

        <div class="grid gap-4 sm:grid-cols-2">
          <TranslationTabs
            id="instruction-tools"
            v-model="form.toolsRequired"
            :ar="form.toolsRequiredAr"
            :label="t('workInstructions.fields.tools')"
            :placeholder="t('workInstructions.placeholders.tools')"
            :error="errors.tools_required"
            :rows="3"
          />

          <TranslationTabs
            id="instruction-materials"
            v-model="form.materialsRequired"
            :ar="form.materialsRequiredAr"
            :label="t('workInstructions.fields.materials')"
            :placeholder="t('workInstructions.placeholders.materials')"
            :error="errors.materials_required"
            :rows="3"
          />
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeForm">
            {{ t('workInstructions.cancel') }}
          </Button>
          <Button type="submit" form="instruction-form" :loading="saving">
            {{ isEditing ? t('workInstructions.saveChanges') : t('workInstructions.create') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Read-only dialog -->
    <Popup
      :title="t('workInstructions.viewTitle')"
      size="lg"
      :visible="showViewPopup"
      @update:visible="showViewPopup = $event"
    >
      <template v-if="viewing">
        <div class="rounded-card border border-line bg-surface-muted/60 p-4">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="text-base font-semibold text-fg">
                <LocalizedText :en="viewing.title" :ar="viewing.title_ar" />
              </p>
              <p class="mt-1 text-sm text-fg-muted">
                <LocalizedText
                  v-if="viewing.step_description || viewing.step_description_ar"
                  :en="viewing.step_description"
                  :ar="viewing.step_description_ar"
                />
                <span v-else>{{ t('workInstructions.noDescription') }}</span>
              </p>
            </div>
            <Badge :tone="statusTone(viewing.status)" dot>
              {{ enumLabel('jobCardStatus', viewing.status) }}
            </Badge>
          </div>
        </div>

        <dl class="mt-4 grid grid-cols-2 gap-4">
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              {{ t('workInstructions.details.steps') }}
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ viewingSteps.length }}</dd>
          </div>
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              {{ t('workInstructions.details.tools') }}
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ viewingTools || '—' }}</dd>
          </div>
        </dl>

        <section class="mt-5">
          <h3 class="text-sm font-semibold text-fg">{{ t('workInstructions.details.steps') }}</h3>
          <ol v-if="viewingSteps.length" class="mt-2 space-y-2">
            <li
              v-for="(step, index) in viewingSteps"
              :key="index"
              class="flex items-start gap-3 rounded-card border border-line bg-surface p-3"
            >
              <span
                class="grid size-6 shrink-0 place-items-center rounded-full bg-accent-soft text-xs font-semibold text-accent tabular-nums"
                aria-hidden="true"
              >
                {{ index + 1 }}
              </span>
              <p class="text-sm text-fg">{{ step }}</p>
            </li>
          </ol>
          <p v-else class="mt-2 text-sm text-fg-subtle">{{ t('workInstructions.details.noSteps') }}</p>
        </section>

        <section class="mt-5">
          <h3 class="text-sm font-semibold text-fg">{{ t('workInstructions.details.materials') }}</h3>
          <p class="mt-1 text-sm text-fg-muted">{{ viewingMaterials || '—' }}</p>
        </section>
      </template>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showViewPopup = false">
            {{ t('workInstructions.close') }}
          </Button>
          <Button v-if="canManage && viewing" @click="editViewing">
            {{ t('actions.edit') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  CircleAlert,
  ClipboardList,
  Eye,
  Pencil,
  Plus,
  Search,
  Trash2,
  X,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import BilingualField from '@/ui/BilingualField.vue'
import TranslationTabs from '@/ui/TranslationTabs.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'

const { t } = useI18n()

const INSTRUCTIONS_URL = `${baseApiUrl}/work_instructions/`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface WorkInstructionRow {
  id: number
  title: string
  title_ar?: string
  task_steps: string
  task_steps_ar?: string
  tools_required: string
  tools_required_ar?: string
  materials_required: string
  materials_required_ar?: string
  step_description: string
  step_description_ar?: string
  status: string
}

interface InstructionForm {
  id: number | null
  title: string
  titleAr: string
  status: string
  stepDescription: string
  stepDescriptionAr: string
  steps: string[]
  stepsAr: string[]
  toolsRequired: string
  toolsRequiredAr: string
  materialsRequired: string
  materialsRequiredAr: string
}

defineProps<{
  showWorkinstructionPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits<{
  (event: 'update:showWorkinstructionPopup', value: boolean): void
}>()

const userStore = useUserStore()
const canManage = computed(() => userStore.user?.role === 'Production Manager')

const workInstructions = ref<WorkInstructionRow[]>([])
const loading = ref(false)
const listError = ref('')

const searchQuery = ref('')
const statusFilter = ref('')

const showFormPopup = ref(false)
const showViewPopup = ref(false)
const viewing = ref<WorkInstructionRow | null>(null)

const saving = ref(false)
const errors = ref<Record<string, string>>({})
const stepErrors = ref<Record<number, string>>({})

const emptyForm = (): InstructionForm => ({
  id: null,
  title: '',
  titleAr: '',
  status: 'Not Started',
  stepDescription: '',
  stepDescriptionAr: '',
  steps: [''],
  stepsAr: [''],
  toolsRequired: '',
  toolsRequiredAr: '',
  materialsRequired: '',
  materialsRequiredAr: '',
})

const form = ref<InstructionForm>(emptyForm())
const isEditing = computed(() => form.value.id !== null)

const hasActiveFilters = computed(
  () => searchQuery.value.trim() !== '' || statusFilter.value !== '',
)

// The API accepts `search`/`status` but does not filter on them yet, so the same
// request is sent (unchanged behaviour) and the fetched rows are narrowed here.
const filteredInstructions = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  return workInstructions.value.filter((instruction) => {
    if (statusFilter.value && instruction.status !== statusFilter.value) return false
    if (!query) return true
    return [
      instruction.title,
      instruction.title_ar,
      instruction.step_description,
      instruction.step_description_ar,
      instruction.task_steps,
      instruction.task_steps_ar,
      instruction.tools_required,
      instruction.tools_required_ar,
      instruction.materials_required,
      instruction.materials_required_ar,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
  })
})

const splitSteps = (value?: string | null) =>
  (value ?? '')
    .split('\n')
    .map((step) => step.trim())
    .filter(Boolean)

const stepCount = (instruction: WorkInstructionRow) =>
  splitSteps(pickLocalized(instruction.task_steps, instruction.task_steps_ar)).length

const viewingSteps = computed(() =>
  splitSteps(pickLocalized(viewing.value?.task_steps, viewing.value?.task_steps_ar)),
)
const viewingTools = computed(() =>
  pickLocalized(viewing.value?.tools_required, viewing.value?.tools_required_ar),
)
const viewingMaterials = computed(() =>
  pickLocalized(viewing.value?.materials_required, viewing.value?.materials_required_ar),
)

const statusTone = (status: string): BadgeTone => {
  switch (status) {
    case 'Completed':
      return 'success'
    case 'In Progress':
      return 'info'
    case 'Not Started':
      return 'neutral'
    default:
      return 'neutral'
  }
}

const stepError = (index: number) => stepErrors.value[index]

const clearError = (field: string) => {
  delete errors.value[field]
}

const clearStepError = (index: number) => {
  delete stepErrors.value[index]
  delete errors.value.task_steps
}

let requestId = 0
let debounceHandle: ReturnType<typeof setTimeout> | null = null

const fetchWorkInstructions = async () => {
  const currentRequest = ++requestId
  loading.value = true
  listError.value = ''
  try {
    const params: Record<string, string> = {}
    if (searchQuery.value.trim()) params.search = searchQuery.value.trim()
    if (statusFilter.value) params.status = statusFilter.value

    const { data } = await axios.get(INSTRUCTIONS_URL, { params })
    if (currentRequest !== requestId) return
    workInstructions.value = Array.isArray(data) ? data : []
  } catch (error) {
    if (currentRequest !== requestId) return
    console.error('Error fetching work instructions:', error)
    listError.value = t('workInstructions.loadFailed')
  } finally {
    if (currentRequest === requestId) loading.value = false
  }
}

const scheduleFetch = () => {
  if (debounceHandle) clearTimeout(debounceHandle)
  debounceHandle = setTimeout(() => {
    fetchWorkInstructions()
  }, 300)
}

watch([searchQuery, statusFilter], () => {
  scheduleFetch()
})

const clearFilters = () => {
  searchQuery.value = ''
  statusFilter.value = ''
}

const fetchInstructionById = async (id: number): Promise<WorkInstructionRow | null> => {
  try {
    const { data } = await axios.get(`${INSTRUCTIONS_URL}${id}/`)
    return data as WorkInstructionRow
  } catch (error) {
    console.error(`Error fetching work instruction ${id}:`, error)
    toast.error(t('workInstructions.toasts.loadFailed'), t('workInstructions.toasts.tryAgain'))
    return null
  }
}

const toForm = (instruction: WorkInstructionRow): InstructionForm => {
  const steps = splitSteps(instruction.task_steps)
  return {
    id: instruction.id,
    title: instruction.title,
    titleAr: instruction.title_ar ?? '',
    status: instruction.status,
    stepDescription: instruction.step_description ?? '',
    stepDescriptionAr: instruction.step_description_ar ?? '',
    steps: steps.length ? steps : [''],
    stepsAr: splitSteps(instruction.task_steps_ar).length
      ? splitSteps(instruction.task_steps_ar)
      : [''],
    toolsRequired: instruction.tools_required ?? '',
    toolsRequiredAr: instruction.tools_required_ar ?? '',
    materialsRequired: instruction.materials_required ?? '',
    materialsRequiredAr: instruction.materials_required_ar ?? '',
  }
}

const createInstruction = () => {
  form.value = emptyForm()
  errors.value = {}
  stepErrors.value = {}
  showFormPopup.value = true
}

const closeForm = () => {
  showFormPopup.value = false
  errors.value = {}
  stepErrors.value = {}
}

const editWorkInstruction = async (id: number) => {
  const instruction = await fetchInstructionById(id)
  if (!instruction) return
  form.value = toForm(instruction)
  errors.value = {}
  stepErrors.value = {}
  showViewPopup.value = false
  showFormPopup.value = true
}

const editViewing = () => {
  if (viewing.value) editWorkInstruction(viewing.value.id)
}

const viewWorkInstruction = async (id: number) => {
  const instruction = await fetchInstructionById(id)
  if (!instruction) return
  viewing.value = instruction
  showViewPopup.value = true
}

const addStep = () => {
  form.value.steps.push('')
  form.value.stepsAr.push('')
  clearError('task_steps')
}

const removeStep = (index: number) => {
  form.value.steps.splice(index, 1)
  form.value.stepsAr.splice(index, 1)
  stepErrors.value = {}
  clearError('task_steps')
}

const validate = () => {
  errors.value = {}
  stepErrors.value = {}
  let isValid = true

  if (!form.value.title.trim()) {
    errors.value.title = t('workInstructions.errors.titleRequired')
    isValid = false
  }

  if (!form.value.stepDescription.trim()) {
    errors.value.step_description = t('workInstructions.errors.descriptionRequired')
    isValid = false
  }

  form.value.steps.forEach((step, index) => {
    if (!step.trim()) {
      stepErrors.value[index] = t('workInstructions.errors.stepRequired')
      isValid = false
    }
  })

  if (form.value.steps.length === 0 || splitSteps(form.value.steps.join('\n')).length === 0) {
    errors.value.task_steps = t('workInstructions.errors.stepsRequired')
    isValid = false
  }

  if (!form.value.toolsRequired.trim()) {
    errors.value.tools_required = t('workInstructions.errors.toolsRequired')
    isValid = false
  }

  if (!form.value.materialsRequired.trim()) {
    errors.value.materials_required = t('workInstructions.errors.materialsRequired')
    isValid = false
  }

  if (!isValid) {
    toast.error(
      t('workInstructions.errors.checkFields'),
      t('workInstructions.errors.missingDetails'),
    )
  }

  return isValid
}

const saveInstruction = async () => {
  if (saving.value || !validate()) return

  const payload = {
    title: form.value.title.trim(),
    title_ar: form.value.titleAr.trim(),
    status: form.value.status,
    step_description: form.value.stepDescription.trim(),
    step_description_ar: form.value.stepDescriptionAr.trim(),
    task_steps: splitSteps(form.value.steps.join('\n')).join('\n'),
    task_steps_ar: splitSteps(form.value.stepsAr.join('\n')).join('\n'),
    tools_required: form.value.toolsRequired.trim(),
    tools_required_ar: form.value.toolsRequiredAr.trim(),
    materials_required: form.value.materialsRequired.trim(),
    materials_required_ar: form.value.materialsRequiredAr.trim(),
  }

  saving.value = true
  try {
    if (form.value.id) {
      await axios.put(`${INSTRUCTIONS_URL}${form.value.id}/`, payload)
      toast.success(t('workInstructions.toasts.updated'), pickLocalized(payload.title, payload.title_ar))
    } else {
      await axios.post(INSTRUCTIONS_URL, payload)
      toast.success(t('workInstructions.toasts.created'), pickLocalized(payload.title, payload.title_ar))
    }
    closeForm()
    await fetchWorkInstructions()
  } catch (error: any) {
    console.error('Error saving work instruction:', error)
    applyApiErrors(error?.response?.data)
    toast.error(t('workInstructions.toasts.saveFailed'), t('validation.fixErrors'))
  } finally {
    saving.value = false
  }
}

const applyApiErrors = (data: unknown) => {
  errors.value = {}
  stepErrors.value = {}
  if (!data || typeof data !== 'object') return

  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    errors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const deleteWorkInstruction = async (instruction: WorkInstructionRow) => {
  const confirmed = await confirmAction({
    title: t('workInstructions.deleteTitle'),
    message: t('workInstructions.deleteMessage', {
      name: pickLocalized(instruction.title, instruction.title_ar),
    }),
    confirmLabel: t('workInstructions.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = workInstructions.value.findIndex((row) => row.id === instruction.id)
  if (index === -1) return

  const removed = workInstructions.value[index]
  workInstructions.value.splice(index, 1)

  try {
    await axios.delete(`${INSTRUCTIONS_URL}${instruction.id}/`)
    toast.success(
      t('workInstructions.toasts.deleted'),
      pickLocalized(instruction.title, instruction.title_ar),
    )
  } catch (error) {
    console.error(`Error deleting work instruction ${instruction.id}:`, error)
    if (removed) workInstructions.value.splice(index, 0, removed)
    toast.error(t('workInstructions.toasts.deleteFailed'), t('workInstructions.toasts.restored'))
  }
}

onMounted(() => {
  fetchWorkInstructions()
})

onBeforeUnmount(() => {
  if (debounceHandle) clearTimeout(debounceHandle)
})
</script>
