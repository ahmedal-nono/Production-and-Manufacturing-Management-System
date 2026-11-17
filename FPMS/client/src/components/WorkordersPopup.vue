<template>
  <div>
    <Popup modern
      :embedded="embedded"
      :visible="showWorkordersPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkordersPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="relative w-full sm:max-w-sm">
          <label for="work-order-search" class="sr-only">Search work orders</label>
          <Search
            class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="work-order-search"
            v-model="filters.search"
            type="search"
            placeholder="Search by name or ID"
            :class="searchControlClasses"
          />
        </div>

        <Button class="w-full shrink-0 sm:w-auto" @click="showCreateWorkOrderPopup = true">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          Create work order
        </Button>
      </div>

      <div class="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Status" html-for="work-order-status-filter">
          <select id="work-order-status-filter" v-model="filters.status" :class="controlClasses">
            <option>All Statuses</option>
            <option>Active</option>
            <option>Completed</option>
            <option>Pending</option>
            <option>Inactive</option>
          </select>
        </Field>

        <Field label="Priority" html-for="work-order-priority-filter">
          <select id="work-order-priority-filter" v-model="filters.priority" :class="controlClasses">
            <option>All Priorities</option>
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
          </select>
        </Field>

        <Field label="Due date" html-for="work-order-date-filter">
          <input
            id="work-order-date-filter"
            v-model="filters.date"
            type="date"
            :class="controlClasses"
          />
        </Field>

        <div class="flex items-end">
          <Button variant="ghost" size="sm" :disabled="!hasActiveFilters" @click="clearFilters">
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            Clear filters
          </Button>
        </div>
      </div>

      <p class="mt-4 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="ordersLoading">Loading work orders…</template>
        <template v-else>
          Showing {{ filteredOrders.length }} of {{ orders.length }}
          {{ orders.length === 1 ? 'work order' : 'work orders' }}
        </template>
      </p>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">Work order</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                Instruction
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Line</th>
              <th scope="col" class="px-3 py-2.5 text-right font-semibold">Qty</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Due date</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Priority</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                Production order
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
              <th scope="col" class="px-1 py-2.5 text-right font-semibold xl:px-3">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="ordersLoading" :rows="4" :cols="6" />
            <tr v-else-if="filteredOrders.length === 0">
              <td colspan="9">
                <EmptyState
                  :icon="ClipboardList"
                  :title="hasActiveFilters ? 'No matching work orders' : 'No work orders yet'"
                  :description="
                    hasActiveFilters
                      ? 'Try a different search term or clear the filters.'
                      : 'Create a work order to assign work to a production line.'
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    Clear filters
                  </Button>
                  <Button v-else size="sm" @click="showCreateWorkOrderPopup = true">
                    Create work order
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="order in filteredOrders"
                :key="order.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">{{ order.name }}</p>
                  <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
                </td>
                <td class="hidden px-3 py-3 text-fg-muted min-[1440px]:table-cell">
                  {{ getInstructionTitle(order.work_instruction) }}
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ getProductionLineName(order.production_line) }}
                </td>
                <td class="tabular px-3 py-3 text-right text-fg">
                  {{ order.quantity_required }}
                </td>
                <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                  {{ formatDate(order.due_date) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="priorityTone(order.priority)">{{ order.priority }}</Badge>
                </td>
                <td class="hidden px-3 py-3 text-fg-muted xl:table-cell">
                  {{ getProductionOrderName(order.production_order) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(order.status)" dot>
                    {{ order.status || 'Active' }}
                  </Badge>
                </td>
                <td class="px-1 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton label="View work order" size="sm" @click="viewWorkOrder(order.id)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton label="Edit work order" size="sm" @click="editWorkOrder(order.id)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label="Delete work order"
                      size="sm"
                      @click="deleteWorkOrder(order.id)"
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
        <div v-if="ordersLoading" class="grid gap-3" aria-hidden="true">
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
          v-else-if="filteredOrders.length === 0"
          :icon="ClipboardList"
          :title="hasActiveFilters ? 'No matching work orders' : 'No work orders yet'"
          :description="
            hasActiveFilters
              ? 'Try a different search term or clear the filters.'
              : 'Create a work order to assign work to a production line.'
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            Clear filters
          </Button>
          <Button v-else size="sm" @click="showCreateWorkOrderPopup = true">
            Create work order
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="order in filteredOrders"
            :key="order.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">{{ order.name }}</p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
              </div>
              <Badge :tone="statusTone(order.status)" dot>
                {{ order.status || 'Active' }}
              </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">Quantity</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">{{ order.quantity_required }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Due date</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.due_date) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Instruction</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getInstructionTitle(order.work_instruction) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Production line</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductionLineName(order.production_line) }}
                </dd>
              </div>
              <div class="col-span-2">
                <dt class="text-fg-subtle">Production order</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductionOrderName(order.production_order) }}
                </dd>
              </div>
            </dl>

            <div class="mt-3 flex items-center justify-between gap-3 border-t border-line pt-3">
              <Badge :tone="priorityTone(order.priority)">{{ order.priority }} priority</Badge>

              <div class="flex items-center gap-1">
                <IconButton label="View work order" size="sm" @click="viewWorkOrder(order.id)">
                  <Eye class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton label="Edit work order" size="sm" @click="editWorkOrder(order.id)">
                  <Pencil class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton
                  label="Delete work order"
                  size="sm"
                  @click="deleteWorkOrder(order.id)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create -->
    <Popup modern
      title="Create work order"
      size="xl"
      :visible="showCreateWorkOrderPopup"
      @update:visible="closeCreateDialog"
    >
      <form class="space-y-5" @submit.prevent="createWorkOrder">
        <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
          <div class="space-y-5">
            <section>
              <h3 class="text-sm font-semibold text-fg">Work order</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Input
                  v-model="form.name"
                  label="Name"
                  required
                  placeholder="Work order name"
                  :error="errors.name"
                />

                <Field label="Priority" html-for="create-work-order-priority" :error="errors.priority">
                  <select
                    id="create-work-order-priority"
                    v-model="form.priority"
                    :class="controlClasses"
                  >
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </Field>

                <Field
                  label="Quantity"
                  required
                  html-for="create-work-order-quantity"
                  :error="errors.quantity_required"
                >
                  <input
                    id="create-work-order-quantity"
                    v-model.number="form.quantity_required"
                    type="number"
                    min="1"
                    :class="controlClasses"
                  />
                </Field>

                <Field
                  label="Due date"
                  required
                  html-for="create-work-order-due"
                  :error="errors.due_date"
                >
                  <input
                    id="create-work-order-due"
                    v-model="form.due_date"
                    type="datetime-local"
                    :class="controlClasses"
                  />
                </Field>
              </div>
            </section>

            <section class="border-t border-line pt-4">
              <h3 class="text-sm font-semibold text-fg">Assignment</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Field
                  label="Work instruction"
                  required
                  html-for="create-work-order-instruction"
                  :error="errors.work_instruction"
                  :hint="
                    workInstructions.length ? undefined : 'No work instructions are available yet.'
                  "
                >
                  <select
                    id="create-work-order-instruction"
                    v-model="form.work_instruction"
                    :class="controlClasses"
                  >
                    <option disabled value="">Select work instruction</option>
                    <option
                      v-for="instruction in workInstructions"
                      :key="instruction.id"
                      :value="instruction.id"
                    >
                      {{ instruction.title }}
                    </option>
                  </select>
                </Field>

                <Field
                  label="Production line"
                  required
                  html-for="create-work-order-line"
                  :error="errors.production_line"
                >
                  <select
                    id="create-work-order-line"
                    v-model="form.production_line"
                    :class="controlClasses"
                  >
                    <option disabled value="">Select production line</option>
                    <option v-for="line in productionLines" :key="line.id" :value="line.id">
                      {{ line.line_name }}
                    </option>
                  </select>
                </Field>

                <Field
                  class="sm:col-span-2"
                  label="Production order"
                  html-for="create-work-order-order"
                  :error="errors.production_order"
                  hint="Optional — link this work order to a production order."
                >
                  <select
                    id="create-work-order-order"
                    v-model="form.production_order"
                    :class="controlClasses"
                  >
                    <option value="">No linked production order</option>
                    <option v-for="order in productionOrders" :key="order.id" :value="order.id">
                      {{ order.order_name }}
                    </option>
                  </select>
                </Field>
              </div>
            </section>
          </div>

          <WorkOrderInstructionPreview
            class="self-start"
            :title="previewInstruction?.title"
            :steps="previewSteps"
            :tools="previewTools"
            :materials="previewMaterials"
            :order-name="getProductionOrderName(previewProductionOrder)"
          />
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="closeCreateDialog(false)">Cancel</Button>
          <Button @click="createWorkOrder">Create work order</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit -->
    <Popup modern
      title="Edit work order"
      size="xl"
      :visible="showEditWorkOrderPopup"
      @update:visible="closeEditDialog"
    >
      <form class="space-y-5" @submit.prevent="updateWorkOrder">
        <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
          <div class="space-y-5">
            <section>
              <h3 class="text-sm font-semibold text-fg">Work order</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Input
                  v-model="form.name"
                  label="Name"
                  required
                  placeholder="Work order name"
                  :error="errors.name"
                />

                <Field label="Priority" html-for="edit-work-order-priority" :error="errors.priority">
                  <select
                    id="edit-work-order-priority"
                    v-model="form.priority"
                    :class="controlClasses"
                  >
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </Field>

                <Field
                  label="Quantity"
                  required
                  html-for="edit-work-order-quantity"
                  :error="errors.quantity_required"
                >
                  <input
                    id="edit-work-order-quantity"
                    v-model.number="form.quantity_required"
                    type="number"
                    min="1"
                    :class="controlClasses"
                  />
                </Field>

                <Field
                  label="Due date"
                  required
                  html-for="edit-work-order-due"
                  :error="errors.due_date"
                >
                  <input
                    id="edit-work-order-due"
                    v-model="form.due_date"
                    type="datetime-local"
                    :class="controlClasses"
                  />
                </Field>
              </div>
            </section>

            <section class="border-t border-line pt-4">
              <h3 class="text-sm font-semibold text-fg">Assignment</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Field
                  label="Work instruction"
                  required
                  html-for="edit-work-order-instruction"
                  :error="errors.work_instruction"
                >
                  <select
                    id="edit-work-order-instruction"
                    v-model="form.work_instruction"
                    :class="controlClasses"
                  >
                    <option disabled value="">Select work instruction</option>
                    <option
                      v-for="instruction in workInstructions"
                      :key="instruction.id"
                      :value="instruction.id"
                    >
                      {{ instruction.title }}
                    </option>
                  </select>
                </Field>

                <Field
                  label="Production line"
                  required
                  html-for="edit-work-order-line"
                  :error="errors.production_line"
                >
                  <select
                    id="edit-work-order-line"
                    v-model="form.production_line"
                    :class="controlClasses"
                  >
                    <option disabled value="">Select production line</option>
                    <option v-for="line in productionLines" :key="line.id" :value="line.id">
                      {{ line.line_name }}
                    </option>
                  </select>
                </Field>

                <Field
                  class="sm:col-span-2"
                  label="Production order"
                  html-for="edit-work-order-order"
                  :error="errors.production_order"
                  hint="Optional — link this work order to a production order."
                >
                  <select
                    id="edit-work-order-order"
                    v-model="form.production_order"
                    :class="controlClasses"
                  >
                    <option value="">No linked production order</option>
                    <option v-for="order in productionOrders" :key="order.id" :value="order.id">
                      {{ order.order_name }}
                    </option>
                  </select>
                </Field>
              </div>
            </section>
          </div>

          <WorkOrderInstructionPreview
            class="self-start"
            :title="previewInstruction?.title"
            :steps="previewSteps"
            :tools="previewTools"
            :materials="previewMaterials"
            :order-name="getProductionOrderName(previewProductionOrder)"
          />
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="closeEditDialog(false)">Cancel</Button>
          <Button @click="updateWorkOrder">Save changes</Button>
        </div>
      </template>
    </Popup>

    <!-- View -->
    <Popup modern
      title="Work order details"
      size="xl"
      :visible="showViewWorkOrderPopup"
      @update:visible="(value: boolean) => (showViewWorkOrderPopup = value)"
    >
      <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div class="space-y-5">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="truncate text-base font-semibold text-fg">{{ currentWorkOrder?.name }}</p>
              <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ currentWorkOrder?.id }}</p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <Badge :tone="statusTone(currentWorkOrder?.status)" dot>
                {{ currentWorkOrder?.status || 'Active' }}
              </Badge>
              <Badge :tone="priorityTone(currentWorkOrder?.priority ?? '')">
                {{ currentWorkOrder?.priority }}
              </Badge>
            </div>
          </div>

          <dl class="grid gap-4 border-t border-line pt-4 sm:grid-cols-2">
            <div>
              <dt class="text-xs text-fg-subtle">Work instruction</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getInstructionTitle(currentWorkOrder?.work_instruction) }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">Production line</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getProductionLineName(currentWorkOrder?.production_line) }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">Quantity</dt>
              <dd class="tabular mt-0.5 text-sm font-medium text-fg">
                {{ currentWorkOrder?.quantity_required }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">Due date</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ formatDate(currentWorkOrder?.due_date) || '—' }}
              </dd>
            </div>
            <div class="sm:col-span-2">
              <dt class="text-xs text-fg-subtle">Production order</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getProductionOrderName(currentWorkOrder?.production_order) }}
              </dd>
            </div>
          </dl>
        </div>

        <WorkOrderInstructionPreview
          :title="previewInstruction?.title"
          :steps="previewSteps"
          :tools="previewTools"
          :materials="previewMaterials"
          :order-name="getProductionOrderName(previewProductionOrder)"
        />
      </div>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showViewWorkOrderPopup = false">Close</Button>
          <Button @click="editFromView">
            <template #icon><Pencil class="size-4" aria-hidden="true" /></template>
            Edit work order
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import axios from 'axios'
import { ClipboardList, Eye, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import WorkOrderInstructionPreview from '@/components/WorkOrderInstructionPreview.vue'
import Input from '@/ui/Input.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { baseApiUrl } from '@/api'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

// API configuration
const API_BASE_URL = baseApiUrl
const PRODUCTION_LINES_ENDPOINT = `${API_BASE_URL}/production-lines/`
const WORK_ORDERS_ENDPOINT = `${API_BASE_URL}/work_orders/`
const PRODUCTION_ORDERS_ENDPOINT = `${API_BASE_URL}/production-orders/`
const WORK_INSTRUCTIONS_ENDPOINT = `${API_BASE_URL}/work_instructions/`

// Popup visibility states
const showCreateWorkOrderPopup = ref(false)
const showEditWorkOrderPopup = ref(false)
const showViewWorkOrderPopup = ref(false)

defineProps<{
  showWorkordersPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits([
  'close',
  'submit',
  'update:showWorkordersPopup',
  'update:showCreateWorkOrderPopup',
])

// Filters
const filters = reactive({
  search: '',
  status: 'All Statuses',
  priority: 'All Priorities',
  date: '',
})

// Work orders data
const orders = ref<WorkOrder[]>([])
const ordersLoading = ref(false)
const productionLines = ref<ProductionLine[]>([])
const productionOrders = ref<ProductionOrder[]>([])
const workInstructions = ref<WorkInstruction[]>([])
const currentWorkOrder = ref<WorkOrder | null>(null)
const errors = ref<Record<string, string>>({})

// Form data
const form = reactive({
  id: null as number | null,
  name: '',
  quantity_required: 0 as number | '',
  due_date: '',
  priority: 'Medium',
  work_instruction: '' as number | string,
  production_line: '' as number | string,
  production_order: '' as number | string,
})

// Type definitions
interface WorkOrder {
  id: number
  name: string
  quantity_required: number
  due_date: string
  priority: string
  work_instruction: number
  production_line: number
  production_order?: number | null
  status?: string
}

interface ProductionOrder {
  id: number
  order_name: string
}

interface ProductionLine {
  id: number
  line_name: string
  capacity_limit: number
  maintenance_schedule: string
  preferred_shift: string
  status: string
  oee_target: number
}

interface WorkInstruction {
  id: number
  title: string
  task_steps?: string
  tools_required?: string
  materials_required?: string
}

// Fetch all work orders
const fetchWorkOrders = async () => {
  ordersLoading.value = true
  try {
    const response = await axios.get(WORK_ORDERS_ENDPOINT)
    orders.value = response.data
  } catch (error) {
    toast.error('Could not load work orders')
    console.error('Error fetching work orders:', error)
  } finally {
    ordersLoading.value = false
  }
}

const resetForm = () => {
  form.id = null
  form.name = ''
  form.quantity_required = 0
  form.due_date = ''
  form.priority = 'Medium'
  form.work_instruction = ''
  form.production_line = ''
  form.production_order = ''
  errors.value = {}
}

const closeCreateDialog = (value: boolean) => {
  showCreateWorkOrderPopup.value = value
  if (!value) resetForm()
}

const closeEditDialog = (value: boolean) => {
  showEditWorkOrderPopup.value = value
  if (!value) resetForm()
}

const validateForm = (): boolean => {
  errors.value = {}
  let valid = true

  if (!form.name.trim()) {
    errors.value.name = 'Name is required'
    valid = false
  }
  if (!form.quantity_required || Number(form.quantity_required) <= 0) {
    errors.value.quantity_required = 'Enter a quantity greater than zero'
    valid = false
  }
  if (!form.due_date) {
    errors.value.due_date = 'Due date is required'
    valid = false
  }
  if (!form.work_instruction) {
    errors.value.work_instruction = 'Select a work instruction'
    valid = false
  }
  if (!form.production_line) {
    errors.value.production_line = 'Select a production line'
    valid = false
  }

  if (!valid) toast.error('Check the highlighted fields')
  return valid
}

const buildPayload = () => ({
  name: form.name.trim(),
  quantity_required: Number(form.quantity_required),
  due_date: form.due_date,
  priority: form.priority,
  work_instruction: Number(form.work_instruction),
  production_line: Number(form.production_line),
  production_order: form.production_order ? Number(form.production_order) : null,
})

const applyServerErrors = (error: any) => {
  const data = error?.response?.data
  if (data && typeof data === 'object') {
    errors.value = data as Record<string, string>
  }
}

// Create a new work order
const createWorkOrder = async () => {
  if (!validateForm()) return

  try {
    const payload = buildPayload()
    const response = await axios.post(WORK_ORDERS_ENDPOINT, payload)
    orders.value.push(response.data)
    toast.success('Work order created', payload.name)
    showCreateWorkOrderPopup.value = false
    resetForm()
  } catch (error) {
    applyServerErrors(error)
    toast.error('Could not create the work order', 'Please check the highlighted fields.')
    console.error('Error creating work order:', error)
  }
}

// View a work order
const viewWorkOrder = async (id: number) => {
  try {
    const response = await axios.get(`${WORK_ORDERS_ENDPOINT}${id}/`)
    currentWorkOrder.value = response.data
    showViewWorkOrderPopup.value = true
  } catch (error) {
    toast.error('Could not load the work order')
    console.error('Error fetching work order:', error)
  }
}

const editFromView = () => {
  const id = currentWorkOrder.value?.id
  showViewWorkOrderPopup.value = false
  if (id) editWorkOrder(id)
}

// Edit a work order
const editWorkOrder = async (id: number) => {
  try {
    const response = await axios.get(`${WORK_ORDERS_ENDPOINT}${id}/`)
    const order = response.data

    // Populate form with existing data
    form.id = order.id
    form.name = order.name
    form.quantity_required = order.quantity_required
    form.due_date = order.due_date.slice(0, 16) // Convert to datetime-local format
    form.priority = order.priority
    form.work_instruction = order.work_instruction
    form.production_line = order.production_line
    form.production_order = order.production_order ?? ''
    errors.value = {}

    showEditWorkOrderPopup.value = true
  } catch (error) {
    toast.error('Could not load the work order for editing')
    console.error('Error fetching work order for edit:', error)
  }
}

// Update a work order
const updateWorkOrder = async () => {
  if (!form.id) return
  if (!validateForm()) return

  try {
    const payload = buildPayload()
    const response = await axios.put(`${WORK_ORDERS_ENDPOINT}${form.id}/`, payload)

    // Update the order in the list
    const index = orders.value.findIndex((order) => order.id === form.id)
    if (index !== -1) {
      orders.value[index] = response.data
    }

    toast.success('Work order updated', payload.name)
    showEditWorkOrderPopup.value = false
    resetForm()
  } catch (error) {
    applyServerErrors(error)
    toast.error('Could not update the work order', 'Please check the highlighted fields.')
    console.error('Error updating work order:', error)
  }
}

// Delete a work order
const deleteWorkOrder = async (id: number) => {
  const confirmed = await confirmAction({
    title: 'Delete this work order?',
    message: 'Its job cards and progress will be removed. This cannot be undone.',
    confirmLabel: 'Delete work order',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = orders.value.findIndex((order) => order.id === id)
  if (index === -1) return
  const removed = orders.value[index]
  orders.value.splice(index, 1) // optimistic removal
  try {
    await axios.delete(`${WORK_ORDERS_ENDPOINT}${id}/`)
    toast.success('Work order deleted')
  } catch (error) {
    orders.value.splice(index, 0, removed) // rollback on failure
    toast.error('Could not delete the work order', 'Please try again.')
    console.error('Error deleting work order:', error)
  }
}

// Format date for display. Medium date + short time keeps the table compact.
const dateFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

const formatDate = (dateString?: string) => {
  if (!dateString) return ''
  const date = new Date(dateString)
  if (Number.isNaN(date.getTime())) return dateString
  return dateFormatter.format(date)
}

const hasActiveFilters = computed(
  () =>
    Boolean(filters.search.trim() || filters.date) ||
    filters.status !== 'All Statuses' ||
    filters.priority !== 'All Priorities',
)

const clearFilters = () => {
  filters.search = ''
  filters.status = 'All Statuses'
  filters.priority = 'All Priorities'
  filters.date = ''
}

// Filter work orders
const filteredOrders = computed(() => {
  const searchLower = filters.search.trim().toLowerCase()
  return orders.value.filter((order) => {
    const matchesSearch =
      !searchLower ||
      order.id.toString().includes(searchLower) ||
      order.name.toLowerCase().includes(searchLower)

    const matchesStatus = filters.status === 'All Statuses' || order.status === filters.status

    const matchesPriority =
      filters.priority === 'All Priorities' || order.priority === filters.priority

    const matchesDate = !filters.date || (order.due_date || '').slice(0, 10) === filters.date

    return matchesSearch && matchesStatus && matchesPriority && matchesDate
  })
})

const priorityTone = (priority?: string): BadgeTone => {
  switch (priority) {
    case 'High':
      return 'danger'
    case 'Medium':
      return 'warning'
    case 'Low':
      return 'info'
    default:
      return 'neutral'
  }
}

const statusTone = (status?: string): BadgeTone => {
  switch (status) {
    case 'Active':
      return 'success'
    case 'Completed':
      return 'info'
    case 'Pending':
      return 'warning'
    case 'Inactive':
      return 'danger'
    default:
      // The list treats a missing status as Active.
      return status ? 'neutral' : 'success'
  }
}

const fetchProductionLines = async () => {
  try {
    const response = await axios.get(PRODUCTION_LINES_ENDPOINT)
    productionLines.value = response.data
  } catch (error) {
    toast.error('Could not load production lines')
    console.error('Error fetching production lines:', error)
  }
}

const fetchProductionOrders = async () => {
  try {
    const response = await axios.get(PRODUCTION_ORDERS_ENDPOINT)
    productionOrders.value = response.data
  } catch (error) {
    toast.error('Could not load production orders')
    console.error('Error fetching production orders:', error)
  }
}

const getProductionOrderName = (id?: number | null) => {
  if (!id) return '—'
  const order = productionOrders.value.find((o) => o.id === id)
  return order ? order.order_name : `#${id}`
}

const getProductionLineName = (id?: number | null) => {
  if (!id) return '—'
  const line = productionLines.value.find((l) => l.id === id)
  return line ? line.line_name : `#${id}`
}

const findInstruction = (id?: number | string | null) => {
  if (id === undefined || id === null || id === '') return null
  const numericId = typeof id === 'string' ? parseInt(id, 10) : id
  return workInstructions.value.find((instruction) => instruction.id === numericId) ?? null
}

const getInstructionTitle = (id?: number | string | null) => {
  const instruction = findInstruction(id)
  if (instruction) return instruction.title
  return id ? `#${id}` : '—'
}

// Which work instruction to preview: the viewed order when the view popup
// is open, otherwise the instruction selected in the create/edit form.
const previewInstructionId = computed(() => {
  if (showViewWorkOrderPopup.value && currentWorkOrder.value) {
    return currentWorkOrder.value.work_instruction
  }
  return form.work_instruction
})

const previewProductionOrder = computed(() => {
  if (showViewWorkOrderPopup.value && currentWorkOrder.value) {
    return currentWorkOrder.value.production_order
  }
  return form.production_order ? Number(form.production_order) : null
})

const previewInstruction = computed(() => findInstruction(previewInstructionId.value))

const previewSteps = computed(() => {
  const steps = previewInstruction.value?.task_steps
  if (!steps) return []
  return steps
    .split('\n')
    .map((step) => step.trim())
    .filter((step) => step.length > 0)
})

const previewTools = computed(() => previewInstruction.value?.tools_required ?? '')
const previewMaterials = computed(() => previewInstruction.value?.materials_required ?? '')

const fetchWorkInstructions = async () => {
  try {
    const response = await axios.get(WORK_INSTRUCTIONS_ENDPOINT)
    workInstructions.value = response.data
  } catch (error) {
    toast.error('Could not load work instructions')
    console.error('Error fetching work instructions:', error)
  }
}

// Load all reference data once, in parallel.
onMounted(() => {
  fetchWorkOrders()
  fetchProductionLines()
  fetchWorkInstructions()
  fetchProductionOrders()
})
</script>
