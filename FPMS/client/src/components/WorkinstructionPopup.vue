<template>
  <div>
    <Popup
      modern
      :embedded="embedded"
      :visible="showWorkinstructionPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkinstructionPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="instruction-search" class="sr-only">Search work instructions</label>
            <Search
              class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="instruction-search"
              v-model="searchQuery"
              type="search"
              placeholder="Search by title or keyword"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="instruction-status-filter" class="sr-only">Filter by status</label>
            <select id="instruction-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="">All statuses</option>
              <option value="Not Started">Not Started</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="createInstruction">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          New instruction
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="loading">Loading work instructions…</template>
          <template v-else>
            Showing {{ filteredInstructions.length }} of {{ workInstructions.length }}
            {{ workInstructions.length === 1 ? 'instruction' : 'instructions' }}
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          Clear filters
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
        <Button variant="secondary" size="sm" @click="fetchWorkInstructions">Retry</Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">Instruction</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                Tools required
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Steps</th>
              <th
                v-if="canManage"
                scope="col"
                class="px-2 py-2.5 text-right font-semibold xl:px-3"
              >
                Actions
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="loading" :rows="4" :cols="4" />
            <tr v-else-if="filteredInstructions.length === 0">
              <td :colspan="canManage ? 5 : 4">
                <EmptyState
                  :icon="ClipboardList"
                  :title="hasActiveFilters ? 'No matching instructions' : 'No work instructions yet'"
                  :description="
                    hasActiveFilters
                      ? 'Try a different search term or status.'
                      : 'Work instructions describe the steps, tools and materials operators need.'
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    Clear filters
                  </Button>
                  <Button v-else-if="canManage" size="sm" @click="createInstruction">
                    New instruction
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
                  <p class="font-medium text-fg">{{ instruction.title }}</p>
                  <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle">
                    {{ instruction.step_description || 'No description' }}
                  </p>
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(instruction.status)" dot>{{ instruction.status }}</Badge>
                </td>
                <td class="hidden max-w-[16rem] px-3 py-3 text-fg-muted lg:table-cell">
                  <p class="truncate">{{ instruction.tools_required || '—' }}</p>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ stepCount(instruction) }}
                </td>
                <td v-if="canManage" class="px-2 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton
                      label="View instruction"
                      size="sm"
                      @click="viewWorkInstruction(instruction.id)"
                    >
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label="Edit instruction"
                      size="sm"
                      @click="editWorkInstruction(instruction.id)"
                    >
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label="Delete instruction"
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
          :title="hasActiveFilters ? 'No matching instructions' : 'No work instructions yet'"
          :description="
            hasActiveFilters
              ? 'Try a different search term or status.'
              : 'Work instructions describe the steps, tools and materials operators need.'
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            Clear filters
          </Button>
          <Button v-else-if="canManage" size="sm" @click="createInstruction">
            New instruction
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
                <p class="truncate text-sm font-semibold text-fg">{{ instruction.title }}</p>
                <p class="mt-0.5 line-clamp-2 text-xs text-fg-subtle">
                  {{ instruction.step_description || 'No description' }}
                </p>
              </div>
              <Badge :tone="statusTone(instruction.status)" dot>{{ instruction.status }}</Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">Steps</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ stepCount(instruction) }}</dd>
              </div>
              <div class="min-w-0">
                <dt class="text-fg-subtle">Tools</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ instruction.tools_required || '—' }}
                </dd>
              </div>
            </dl>

            <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
              <Button variant="secondary" size="sm" @click="viewWorkInstruction(instruction.id)">
                View
              </Button>
              <Button variant="secondary" size="sm" @click="editWorkInstruction(instruction.id)">
                Edit
              </Button>
              <Button variant="danger" size="sm" @click="deleteWorkInstruction(instruction)">
                Delete
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create / edit dialog -->
    <Popup
      modern
      :title="isEditing ? 'Edit work instruction' : 'New work instruction'"
      size="xl"
      :visible="showFormPopup"
      @update:visible="closeForm"
    >
      <form id="instruction-form" class="space-y-5" novalidate @submit.prevent="saveInstruction">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            label="Title"
            html-for="instruction-title"
            required
            :error="errors.title"
          >
            <input
              id="instruction-title"
              v-model="form.title"
              type="text"
              maxlength="255"
              placeholder="e.g. Brake system assembly"
              :class="controlClasses"
              :aria-invalid="errors.title ? true : undefined"
              @input="clearError('title')"
            />
          </Field>

          <Field label="Status" html-for="instruction-status" :error="errors.status">
            <select id="instruction-status" v-model="form.status" :class="controlClasses">
              <option value="Not Started">Not Started</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
            </select>
          </Field>

          <Field
            class="sm:col-span-2"
            label="Overall description"
            html-for="instruction-description"
            required
            :error="errors.step_description"
          >
            <textarea
              id="instruction-description"
              v-model="form.stepDescription"
              rows="3"
              placeholder="What does this instruction cover?"
              :class="textareaClasses"
              :aria-invalid="errors.step_description ? true : undefined"
              @input="clearError('step_description')"
            />
          </Field>
        </div>

        <section>
          <div class="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h3 class="text-sm font-semibold text-fg">Step-by-step instructions</h3>
              <p class="mt-0.5 text-xs text-fg-subtle">
                Each step becomes a task when a work order uses this instruction.
              </p>
            </div>
            <Button type="button" variant="secondary" size="sm" @click="addStep">
              <template #icon><Plus class="size-4" aria-hidden="true" /></template>
              Add step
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
                <label
                  :for="`instruction-step-${index}`"
                  class="text-xs font-semibold tracking-wide text-fg-muted uppercase"
                >
                  Step {{ index + 1 }}
                </label>
                <IconButton
                  :label="`Remove step ${index + 1}`"
                  size="sm"
                  class="text-danger hover:bg-danger-soft hover:text-danger"
                  @click="removeStep(index)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
              <textarea
                :id="`instruction-step-${index}`"
                v-model="form.steps[index]"
                rows="2"
                placeholder="Describe this step"
                :class="[textareaClasses, 'mt-2']"
                :aria-invalid="stepError(index) ? true : undefined"
                @input="clearStepError(index)"
              />
              <p v-if="stepError(index)" class="mt-1 text-xs text-danger">{{ stepError(index) }}</p>
            </li>
          </ul>
        </section>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            label="Tools required"
            html-for="instruction-tools"
            required
            :error="errors.tools_required"
          >
            <textarea
              id="instruction-tools"
              v-model="form.toolsRequired"
              rows="3"
              placeholder="e.g. Saw, welder, torque wrench"
              :class="textareaClasses"
              :aria-invalid="errors.tools_required ? true : undefined"
              @input="clearError('tools_required')"
            />
          </Field>

          <Field
            label="Materials required"
            html-for="instruction-materials"
            required
            :error="errors.materials_required"
          >
            <textarea
              id="instruction-materials"
              v-model="form.materialsRequired"
              rows="3"
              placeholder="e.g. Steel sheet, bolts, sealant"
              :class="textareaClasses"
              :aria-invalid="errors.materials_required ? true : undefined"
              @input="clearError('materials_required')"
            />
          </Field>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeForm">Cancel</Button>
          <Button type="submit" form="instruction-form" :loading="saving">
            {{ isEditing ? 'Save changes' : 'Create instruction' }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Read-only dialog -->
    <Popup
      modern
      title="Work instruction"
      size="lg"
      :visible="showViewPopup"
      @update:visible="showViewPopup = $event"
    >
      <template v-if="viewing">
        <div class="rounded-card border border-line bg-surface-muted/60 p-4">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="text-base font-semibold text-fg">{{ viewing.title }}</p>
              <p class="mt-1 text-sm text-fg-muted">
                {{ viewing.step_description || 'No description' }}
              </p>
            </div>
            <Badge :tone="statusTone(viewing.status)" dot>{{ viewing.status }}</Badge>
          </div>
        </div>

        <dl class="mt-4 grid grid-cols-2 gap-4">
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Steps</dt>
            <dd class="mt-1 text-sm text-fg">{{ viewingSteps.length }}</dd>
          </div>
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Tools</dt>
            <dd class="mt-1 text-sm text-fg">{{ viewing.tools_required || '—' }}</dd>
          </div>
        </dl>

        <section class="mt-5">
          <h3 class="text-sm font-semibold text-fg">Steps</h3>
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
          <p v-else class="mt-2 text-sm text-fg-subtle">No steps defined.</p>
        </section>

        <section class="mt-5">
          <h3 class="text-sm font-semibold text-fg">Materials</h3>
          <p class="mt-1 text-sm text-fg-muted">{{ viewing.materials_required || '—' }}</p>
        </section>
      </template>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showViewPopup = false">Close</Button>
          <Button v-if="canManage && viewing" @click="editViewing">Edit</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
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
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'

const INSTRUCTIONS_URL = `${baseApiUrl}/work_instructions/`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface WorkInstructionRow {
  id: number
  title: string
  task_steps: string
  tools_required: string
  materials_required: string
  step_description: string
  status: string
}

interface InstructionForm {
  id: number | null
  title: string
  status: string
  stepDescription: string
  steps: string[]
  toolsRequired: string
  materialsRequired: string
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
  status: 'Not Started',
  stepDescription: '',
  steps: [''],
  toolsRequired: '',
  materialsRequired: '',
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
      instruction.step_description,
      instruction.task_steps,
      instruction.tools_required,
      instruction.materials_required,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
  })
})

const splitSteps = (value?: string | null) =>
  (value ?? '')
    .split('\n')
    .map((step) => step.trim())
    .filter(Boolean)

const stepCount = (instruction: WorkInstructionRow) => splitSteps(instruction.task_steps).length

const viewingSteps = computed(() => splitSteps(viewing.value?.task_steps))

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
    listError.value = 'Failed to load work instructions.'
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
    toast.error('Could not load the instruction', 'Please try again.')
    return null
  }
}

const toForm = (instruction: WorkInstructionRow): InstructionForm => {
  const steps = splitSteps(instruction.task_steps)
  return {
    id: instruction.id,
    title: instruction.title,
    status: instruction.status,
    stepDescription: instruction.step_description ?? '',
    steps: steps.length ? steps : [''],
    toolsRequired: instruction.tools_required ?? '',
    materialsRequired: instruction.materials_required ?? '',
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
  clearError('task_steps')
}

const removeStep = (index: number) => {
  form.value.steps.splice(index, 1)
  stepErrors.value = {}
  clearError('task_steps')
}

const validate = () => {
  errors.value = {}
  stepErrors.value = {}
  let isValid = true

  if (!form.value.title.trim()) {
    errors.value.title = 'Title is required'
    isValid = false
  }

  if (!form.value.stepDescription.trim()) {
    errors.value.step_description = 'Description is required'
    isValid = false
  }

  form.value.steps.forEach((step, index) => {
    if (!step.trim()) {
      stepErrors.value[index] = 'Describe this step or remove it'
      isValid = false
    }
  })

  if (form.value.steps.length === 0 || splitSteps(form.value.steps.join('\n')).length === 0) {
    errors.value.task_steps = 'Add at least one step with content.'
    isValid = false
  }

  if (!form.value.toolsRequired.trim()) {
    errors.value.tools_required = 'Tools are required'
    isValid = false
  }

  if (!form.value.materialsRequired.trim()) {
    errors.value.materials_required = 'Materials are required'
    isValid = false
  }

  if (!isValid) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
  }

  return isValid
}

const saveInstruction = async () => {
  if (saving.value || !validate()) return

  const payload = {
    title: form.value.title.trim(),
    status: form.value.status,
    step_description: form.value.stepDescription.trim(),
    task_steps: splitSteps(form.value.steps.join('\n')).join('\n'),
    tools_required: form.value.toolsRequired.trim(),
    materials_required: form.value.materialsRequired.trim(),
  }

  saving.value = true
  try {
    if (form.value.id) {
      await axios.put(`${INSTRUCTIONS_URL}${form.value.id}/`, payload)
      toast.success('Instruction updated', payload.title)
    } else {
      await axios.post(INSTRUCTIONS_URL, payload)
      toast.success('Instruction created', payload.title)
    }
    closeForm()
    await fetchWorkInstructions()
  } catch (error: any) {
    console.error('Error saving work instruction:', error)
    applyApiErrors(error?.response?.data)
    toast.error('Could not save the instruction', 'Please check the highlighted fields.')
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
    title: 'Delete work instruction?',
    message: `${instruction.title} will be removed permanently.`,
    confirmLabel: 'Delete instruction',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = workInstructions.value.findIndex((row) => row.id === instruction.id)
  if (index === -1) return

  const removed = workInstructions.value[index]
  workInstructions.value.splice(index, 1)

  try {
    await axios.delete(`${INSTRUCTIONS_URL}${instruction.id}/`)
    toast.success('Instruction deleted', instruction.title)
  } catch (error) {
    console.error(`Error deleting work instruction ${instruction.id}:`, error)
    if (removed) workInstructions.value.splice(index, 0, removed)
    toast.error('Could not delete the instruction', 'It was restored — please try again.')
  }
}

onMounted(() => {
  fetchWorkInstructions()
})

onBeforeUnmount(() => {
  if (debounceHandle) clearTimeout(debounceHandle)
})
</script>
