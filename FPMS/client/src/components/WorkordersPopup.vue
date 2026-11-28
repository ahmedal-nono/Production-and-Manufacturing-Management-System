<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showWorkordersPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkordersPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="relative w-full sm:max-w-sm">
          <label for="work-order-search" class="sr-only">{{ t('workorders.searchLabel') }}</label>
          <Search
            class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="work-order-search"
            v-model="filters.search"
            type="search"
            :placeholder="t('workorders.searchPlaceholder')"
            :class="searchControlClasses"
          />
        </div>

        <Button class="w-full shrink-0 sm:w-auto" @click="showCreateWorkOrderPopup = true">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('workorders.create') }}
        </Button>
      </div>

      <div class="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field :label="t('common.status')" html-for="work-order-status-filter">
          <select id="work-order-status-filter" v-model="filters.status" :class="controlClasses">
            <option value="All Statuses">{{ t('common.allStatuses') }}</option>
            <option v-for="status in workOrderStatusOptions" :key="status" :value="status">
              {{ enumLabel('workOrderStatus', status) }}
            </option>
          </select>
        </Field>

        <Field :label="t('workorders.fields.priority')" html-for="work-order-priority-filter">
          <select id="work-order-priority-filter" v-model="filters.priority" :class="controlClasses">
            <option value="All Priorities">{{ t('common.allPriorities') }}</option>
            <option value="High">{{ enumLabel('priority', 'High') }}</option>
            <option value="Medium">{{ enumLabel('priority', 'Medium') }}</option>
            <option value="Low">{{ enumLabel('priority', 'Low') }}</option>
          </select>
        </Field>

        <Field :label="t('common.dueDate')" html-for="work-order-date-filter">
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
            {{ t('workorders.clearFilters') }}
          </Button>
        </div>
      </div>

      <p class="mt-4 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="ordersLoading">{{ t('workorders.loading') }}</template>
        <template v-else>
          {{
            t(
              'workorders.showing',
              { shown: filteredOrders.length, total: orders.length },
              orders.length,
            )
          }}
        </template>
      </p>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('workorders.columns.workOrder') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                {{ t('workorders.columns.instruction') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                {{ t('workorders.columns.line') }}
              </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('workorders.columns.qty') }}</th>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('common.dueDate') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('workorders.columns.priority') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                {{ t('workorders.columns.productionOrder') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('workorders.columns.status') }}
              </th>
              <th scope="col" class="px-1 py-2.5 text-end font-semibold xl:px-3">
                {{ t('workorders.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="ordersLoading" :rows="4" :cols="6" />
            <tr v-else-if="filteredOrders.length === 0">
              <td colspan="9">
                <EmptyState
                  :icon="ClipboardList"
                  :title="
                    hasActiveFilters
                      ? t('workorders.emptyMatchTitle')
                      : t('workorders.emptyTitle')
                  "
                  :description="
                    hasActiveFilters
                      ? t('workorders.emptyMatchHint')
                      : t('workorders.emptyHint')
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    {{ t('workorders.clearFilters') }}
                  </Button>
                  <Button v-else size="sm" @click="showCreateWorkOrderPopup = true">
                    {{ t('workorders.create') }}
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
                  <p class="font-medium text-fg">
                    <LocalizedText :en="order.name" :ar="order.name_ar" />
                  </p>
                  <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
                </td>
                <td class="hidden px-3 py-3 text-fg-muted min-[1440px]:table-cell">
                  {{ getInstructionTitle(order.work_instruction) }}
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ getProductionLineName(order.production_line) }}
                </td>
                <td class="tabular px-3 py-3 text-end text-fg">
                  {{ order.quantity_required }}
                </td>
                <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                  {{ formatDate(order.due_date) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="priorityTone(order.priority)">
                    {{ enumLabel('priority', order.priority) }}
                  </Badge>
                </td>
                <td class="hidden px-3 py-3 text-fg-muted xl:table-cell">
                  {{ getProductionOrderName(order.production_order) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(order.status)" dot>
                    {{ order.status ? enumLabel('workOrderStatus', order.status) : t('workorders.activeDefault') }}
                  </Badge>
                </td>
                <td class="px-1 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('workorders.view')" size="sm" @click="viewWorkOrder(order.id)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton :label="t('workorders.edit')" size="sm" @click="editWorkOrder(order.id)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('workorders.delete')"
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
          :title="hasActiveFilters ? t('workorders.emptyMatchTitle') : t('workorders.emptyTitle')"
          :description="
            hasActiveFilters ? t('workorders.emptyMatchHint') : t('workorders.emptyHint')
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            {{ t('workorders.clearFilters') }}
          </Button>
          <Button v-else size="sm" @click="showCreateWorkOrderPopup = true">
            {{ t('workorders.create') }}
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
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="order.name" :ar="order.name_ar" />
                </p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
              </div>
              <Badge :tone="statusTone(order.status)" dot>
                {{ order.status ? enumLabel('workOrderStatus', order.status) : t('workorders.activeDefault') }}
              </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('common.quantity') }}</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">{{ order.quantity_required }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('common.dueDate') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.due_date) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('workorders.fields.workInstruction') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getInstructionTitle(order.work_instruction) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('workorders.fields.productionLine') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductionLineName(order.production_line) }}
                </dd>
              </div>
              <div class="col-span-2">
                <dt class="text-fg-subtle">{{ t('workorders.fields.productionOrder') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductionOrderName(order.production_order) }}
                </dd>
              </div>
            </dl>

            <div class="mt-3 flex items-center justify-between gap-3 border-t border-line pt-3">
              <Badge :tone="priorityTone(order.priority)">
                  {{ t('workorders.priorityBadge', { priority: enumLabel('priority', order.priority) }) }}
                </Badge>

              <div class="flex items-center gap-1">
                <IconButton :label="t('workorders.view')" size="sm" @click="viewWorkOrder(order.id)">
                  <Eye class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton :label="t('workorders.edit')" size="sm" @click="editWorkOrder(order.id)">
                  <Pencil class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton
                  :label="t('workorders.delete')"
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
    <Popup
      :title="t('workorders.createTitle')"
      size="xl"
      :visible="showCreateWorkOrderPopup"
      @update:visible="closeCreateDialog"
    >
      <form class="space-y-5" @submit.prevent="createWorkOrder">
        <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
          <div class="space-y-5">
            <section>
              <h3 class="text-sm font-semibold text-fg">{{ t('workorders.sections.workOrder') }}</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <BilingualField
                  v-model="form.name"
                  :ar="form.nameAr"
                  :label="t('workorders.fields.name')"
                  required
                  :placeholder="t('workorders.placeholders.name')"
                  :error="errors.name"
                />

                <Field :label="t('workorders.fields.priority')" html-for="create-work-order-priority" :error="errors.priority">
                  <select
                    id="create-work-order-priority"
                    v-model="form.priority"
                    :class="controlClasses"
                  >
                    <option value="High">{{ enumLabel('priority', 'High') }}</option>
                    <option value="Medium">{{ enumLabel('priority', 'Medium') }}</option>
                    <option value="Low">{{ enumLabel('priority', 'Low') }}</option>
                  </select>
                </Field>

                <Field
                  :label="t('workorders.fields.quantity')"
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
                  :label="t('common.dueDate')"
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
              <h3 class="text-sm font-semibold text-fg">{{ t('workorders.sections.assignment') }}</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Field
                  :label="t('workorders.fields.workInstruction')"
                  required
                  html-for="create-work-order-instruction"
                  :error="errors.work_instruction"
                  :hint="
                    workInstructions.length ? undefined : t('workorders.hints.noInstructions')
                  "
                >
                  <select
                    id="create-work-order-instruction"
                    v-model="form.work_instruction"
                    :class="controlClasses"
                  >
                    <option disabled value="">{{ t('workorders.placeholders.selectInstruction') }}</option>
                    <option
                      v-for="instruction in workInstructions"
                      :key="instruction.id"
                      :value="instruction.id"
                    >
                      {{ pickLocalized(instruction.title, instruction.title_ar) }}
                    </option>
                  </select>
                </Field>

                <Field
                  :label="t('workorders.fields.productionLine')"
                  required
                  html-for="create-work-order-line"
                  :error="errors.production_line"
                >
                  <select
                    id="create-work-order-line"
                    v-model="form.production_line"
                    :class="controlClasses"
                  >
                    <option disabled value="">{{ t('workorders.placeholders.selectLine') }}</option>
                    <option v-for="line in productionLines" :key="line.id" :value="line.id">
                      {{ pickLocalized(line.line_name, line.line_name_ar) }}
                    </option>
                  </select>
                </Field>

                <Field
                  class="sm:col-span-2"
                  :label="t('workorders.fields.productionOrder')"
                  html-for="create-work-order-order"
                  :error="errors.production_order"
                  :hint="t('workorders.hints.optionalOrder')"
                >
                  <select
                    id="create-work-order-order"
                    v-model="form.production_order"
                    :class="controlClasses"
                  >
                    <option value="">{{ t('workorders.placeholders.noLinkedOrder') }}</option>
                    <option v-for="order in productionOrders" :key="order.id" :value="order.id">
                      {{ pickLocalized(order.order_name, order.order_name_ar) }}
                    </option>
                  </select>
                </Field>
              </div>
            </section>
          </div>

          <WorkOrderInstructionPreview
            class="self-start"
            :title="previewTitle"
            :steps="previewSteps"
            :tools="previewTools"
            :materials="previewMaterials"
            :order-name="getProductionOrderName(previewProductionOrder)"
          />
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="closeCreateDialog(false)">
            {{ t('workorders.cancel') }}
          </Button>
          <Button @click="createWorkOrder">{{ t('workorders.create') }}</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit -->
    <Popup
      :title="t('workorders.editTitle')"
      size="xl"
      :visible="showEditWorkOrderPopup"
      @update:visible="closeEditDialog"
    >
      <form class="space-y-5" @submit.prevent="updateWorkOrder">
        <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
          <div class="space-y-5">
            <section>
              <h3 class="text-sm font-semibold text-fg">{{ t('workorders.sections.workOrder') }}</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <BilingualField
                  v-model="form.name"
                  :ar="form.nameAr"
                  :label="t('workorders.fields.name')"
                  required
                  :placeholder="t('workorders.placeholders.name')"
                  :error="errors.name"
                />

                <Field :label="t('workorders.fields.priority')" html-for="edit-work-order-priority" :error="errors.priority">
                  <select
                    id="edit-work-order-priority"
                    v-model="form.priority"
                    :class="controlClasses"
                  >
                    <option value="High">{{ enumLabel('priority', 'High') }}</option>
                    <option value="Medium">{{ enumLabel('priority', 'Medium') }}</option>
                    <option value="Low">{{ enumLabel('priority', 'Low') }}</option>
                  </select>
                </Field>

                <Field
                  :label="t('workorders.fields.quantity')"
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
                  :label="t('common.dueDate')"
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
              <h3 class="text-sm font-semibold text-fg">{{ t('workorders.sections.assignment') }}</h3>
              <div class="mt-3 grid gap-4 sm:grid-cols-2">
                <Field
                  :label="t('workorders.fields.workInstruction')"
                  required
                  html-for="edit-work-order-instruction"
                  :error="errors.work_instruction"
                >
                  <select
                    id="edit-work-order-instruction"
                    v-model="form.work_instruction"
                    :class="controlClasses"
                  >
                    <option disabled value="">{{ t('workorders.placeholders.selectInstruction') }}</option>
                    <option
                      v-for="instruction in workInstructions"
                      :key="instruction.id"
                      :value="instruction.id"
                    >
                      {{ pickLocalized(instruction.title, instruction.title_ar) }}
                    </option>
                  </select>
                </Field>

                <Field
                  :label="t('workorders.fields.productionLine')"
                  required
                  html-for="edit-work-order-line"
                  :error="errors.production_line"
                >
                  <select
                    id="edit-work-order-line"
                    v-model="form.production_line"
                    :class="controlClasses"
                  >
                    <option disabled value="">{{ t('workorders.placeholders.selectLine') }}</option>
                    <option v-for="line in productionLines" :key="line.id" :value="line.id">
                      {{ pickLocalized(line.line_name, line.line_name_ar) }}
                    </option>
                  </select>
                </Field>

                <Field
                  class="sm:col-span-2"
                  :label="t('workorders.fields.productionOrder')"
                  html-for="edit-work-order-order"
                  :error="errors.production_order"
                  :hint="t('workorders.hints.optionalOrder')"
                >
                  <select
                    id="edit-work-order-order"
                    v-model="form.production_order"
                    :class="controlClasses"
                  >
                    <option value="">{{ t('workorders.placeholders.noLinkedOrder') }}</option>
                    <option v-for="order in productionOrders" :key="order.id" :value="order.id">
                      {{ pickLocalized(order.order_name, order.order_name_ar) }}
                    </option>
                  </select>
                </Field>
              </div>
            </section>
          </div>

          <WorkOrderInstructionPreview
            class="self-start"
            :title="previewTitle"
            :steps="previewSteps"
            :tools="previewTools"
            :materials="previewMaterials"
            :order-name="getProductionOrderName(previewProductionOrder)"
          />
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="closeEditDialog(false)">
            {{ t('workorders.cancel') }}
          </Button>
          <Button @click="updateWorkOrder">{{ t('workorders.saveChanges') }}</Button>
        </div>
      </template>
    </Popup>

    <!-- View -->
    <Popup
      :title="t('workorders.viewTitle')"
      size="xl"
      :visible="showViewWorkOrderPopup"
      @update:visible="(value: boolean) => (showViewWorkOrderPopup = value)"
    >
      <div class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div class="space-y-5">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="truncate text-base font-semibold text-fg">
                <LocalizedText :en="currentWorkOrder?.name" :ar="currentWorkOrder?.name_ar" />
              </p>
              <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ currentWorkOrder?.id }}</p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <Badge :tone="statusTone(currentWorkOrder?.status)" dot>
                {{ enumLabel('workOrderStatus', currentWorkOrder?.status ?? 'Pending') }}
              </Badge>
              <Badge :tone="priorityTone(currentWorkOrder?.priority ?? '')">
                {{ enumLabel('priority', currentWorkOrder?.priority ?? '') }}
              </Badge>
            </div>
          </div>

          <div
            v-if="canChangeStatus"
            class="flex flex-col gap-2 border-t border-line pt-4 sm:flex-row sm:items-end"
          >
            <Field
              class="w-full sm:w-48"
              :label="t('workorders.fields.status')"
              html-for="wo-status-view"
            >
              <select id="wo-status-view" v-model="statusDraft" :class="controlClasses">
                <option v-for="status in statusOptions" :key="status" :value="status">
                  {{ enumLabel('workOrderStatus', status) }}
                </option>
              </select>
            </Field>
            <Button
              size="sm"
              :loading="statusSaving"
              :disabled="!currentWorkOrder || statusDraft === currentWorkOrder.status"
              @click="saveStatus"
            >
              {{ t('workorders.saveStatus') }}
            </Button>
            <Button size="sm" variant="secondary" :loading="generatingCards" @click="generateJobCards">
              {{ t('workorders.generateJobCards') }}
            </Button>
          </div>

          <dl class="grid gap-4 border-t border-line pt-4 sm:grid-cols-2">
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('workorders.fields.workInstruction') }}</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getInstructionTitle(currentWorkOrder?.work_instruction) }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('workorders.fields.productionLine') }}</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getProductionLineName(currentWorkOrder?.production_line) }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('common.quantity') }}</dt>
              <dd class="tabular mt-0.5 text-sm font-medium text-fg">
                {{ currentWorkOrder?.quantity_required }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('common.dueDate') }}</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ formatDate(currentWorkOrder?.due_date) || '—' }}
              </dd>
            </div>
            <div class="sm:col-span-2">
              <dt class="text-xs text-fg-subtle">{{ t('workorders.fields.productionOrder') }}</dt>
              <dd class="mt-0.5 text-sm font-medium text-fg">
                {{ getProductionOrderName(currentWorkOrder?.production_order) }}
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('workorders.fields.progress') }}</dt>
              <dd class="tabular mt-0.5 text-sm font-medium text-fg">
                {{ currentWorkOrder?.progress_percent ?? 0 }}%
              </dd>
            </div>
            <div>
              <dt class="text-xs text-fg-subtle">{{ t('workorders.fields.jobCards') }}</dt>
              <dd class="tabular mt-0.5 text-sm font-medium text-fg">
                {{ currentWorkOrder?.completed_job_cards ?? 0 }} /
                {{ currentWorkOrder?.job_cards_count ?? 0 }}
              </dd>
            </div>
          </dl>
        </div>

        <WorkOrderInstructionPreview
          :title="previewTitle"
          :steps="previewSteps"
          :tools="previewTools"
          :materials="previewMaterials"
          :order-name="getProductionOrderName(previewProductionOrder)"
        />
      </div>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showViewWorkOrderPopup = false">
            {{ t('workorders.close') }}
          </Button>
          <Button @click="editFromView">
            <template #icon><Pencil class="size-4" aria-hidden="true" /></template>
            {{ t('workorders.edit') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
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
import BilingualField from '@/ui/BilingualField.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'
import { useUserStore } from '@/stores/user'

const { t } = useI18n()
const { dateTime: formatDate } = useFormatters()
const userStore = useUserStore()

const canChangeStatus = computed(() =>
  ['Admin', 'Production Manager', 'Production Planner', 'Supervisor'].includes(
    userStore.user?.role ?? '',
  ),
)
const statusOptions = [
  'Pending',
  'Released',
  'In Progress',
  'On Hold',
  'Completed',
  'Cancelled',
]
const statusDraft = ref('Pending')
const statusSaving = ref(false)
const generatingCards = ref(false)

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
  nameAr: '',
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
  name_ar?: string
  quantity_required: number
  due_date: string
  priority: string
  work_instruction: number
  production_line: number
  production_order?: number | null
  status?: string
  progress_percent?: number
  job_cards_count?: number
  completed_job_cards?: number
}

interface ProductionOrder {
  id: number
  order_name: string
  order_name_ar?: string
}

interface ProductionLine {
  id: number
  line_name: string
  line_name_ar?: string
  capacity_limit: number
  maintenance_schedule: string
  preferred_shift: string
  status: string
  oee_target: number
}

interface WorkInstruction {
  id: number
  title: string
  title_ar?: string
  task_steps?: string
  task_steps_ar?: string
  tools_required?: string
  tools_required_ar?: string
  materials_required?: string
  materials_required_ar?: string
}

// Fetch all work orders
const fetchWorkOrders = async () => {
  ordersLoading.value = true
  try {
    const response = await axios.get(WORK_ORDERS_ENDPOINT)
    orders.value = response.data
  } catch (error) {
    toast.error(t('workorders.toasts.loadFailed'))
    console.error('Error fetching work orders:', error)
  } finally {
    ordersLoading.value = false
  }
}

const resetForm = () => {
  form.id = null
  form.name = ''
  form.nameAr = ''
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
    errors.value.name = t('workorders.errors.nameRequired')
    valid = false
  }
  if (!form.quantity_required || Number(form.quantity_required) <= 0) {
    errors.value.quantity_required = t('workorders.errors.quantityPositive')
    valid = false
  }
  if (!form.due_date) {
    errors.value.due_date = t('workorders.errors.dueDateRequired')
    valid = false
  }
  if (!form.work_instruction) {
    errors.value.work_instruction = t('workorders.errors.selectInstruction')
    valid = false
  }
  if (!form.production_line) {
    errors.value.production_line = t('workorders.errors.selectLine')
    valid = false
  }

  if (!valid) toast.error(t('workorders.errors.checkFields'))
  return valid
}

const buildPayload = () => ({
  name: form.name.trim(),
  name_ar: form.nameAr.trim(),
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
    toast.success(t('workorders.toasts.created'), pickLocalized(payload.name, payload.name_ar))
    showCreateWorkOrderPopup.value = false
    resetForm()
  } catch (error) {
    applyServerErrors(error)
    toast.error(t('workorders.toasts.createFailed'), t('validation.fixErrors'))
    console.error('Error creating work order:', error)
  }
}

// View a work order
const viewWorkOrder = async (id: number) => {
  try {
    const response = await axios.get(`${WORK_ORDERS_ENDPOINT}${id}/`)
    currentWorkOrder.value = response.data
    statusDraft.value = response.data.status ?? 'Pending'
    showViewWorkOrderPopup.value = true
  } catch (error) {
    toast.error(t('workorders.toasts.loadOneFailed'))
    console.error('Error fetching work order:', error)
  }
}

const extractError = (error: any, fallback: string) => {
  const data = error?.response?.data
  if (data && typeof data === 'object') {
    const message = Object.values(data).flat().join(' ')
    if (message) return message
  }
  return fallback
}

const saveStatus = async () => {
  if (!currentWorkOrder.value || statusSaving.value) return
  statusSaving.value = true
  try {
    const { data } = await axios.patch(
      `${WORK_ORDERS_ENDPOINT}${currentWorkOrder.value.id}/`,
      { status: statusDraft.value },
    )
    currentWorkOrder.value = data
    statusDraft.value = data.status
    const index = orders.value.findIndex((order) => order.id === data.id)
    if (index >= 0) orders.value[index] = data
    toast.success(
      t('workorders.toasts.statusUpdated'),
      enumLabel('workOrderStatus', data.status),
    )
  } catch (error) {
    toast.error(t('workorders.toasts.statusUpdateFailed'), extractError(error, t('workorders.toasts.tryAgain')))
    console.error('Error updating work order status:', error)
  } finally {
    statusSaving.value = false
  }
}

const generateJobCards = async () => {
  if (!currentWorkOrder.value || generatingCards.value) return
  const id = currentWorkOrder.value.id
  generatingCards.value = true
  try {
    const { data } = await axios.post(`${WORK_ORDERS_ENDPOINT}${id}/generate_job_cards/`)
    const refreshed = await axios.get(`${WORK_ORDERS_ENDPOINT}${id}/`)
    currentWorkOrder.value = refreshed.data
    statusDraft.value = refreshed.data.status
    toast.success(
      t('workorders.toasts.jobCardsGenerated'),
      t('workorders.toasts.jobCardsResult', { created: data.created, total: data.total }),
    )
  } catch (error) {
    toast.error(t('workorders.toasts.jobCardsFailed'), extractError(error, t('workorders.toasts.tryAgain')))
    console.error('Error generating job cards:', error)
  } finally {
    generatingCards.value = false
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
    form.nameAr = order.name_ar ?? ''
    form.quantity_required = order.quantity_required
    form.due_date = order.due_date.slice(0, 16) // Convert to datetime-local format
    form.priority = order.priority
    form.work_instruction = order.work_instruction
    form.production_line = order.production_line
    form.production_order = order.production_order ?? ''
    errors.value = {}

    showEditWorkOrderPopup.value = true
  } catch (error) {
    toast.error(t('workorders.toasts.editLoadFailed'))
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

    toast.success(t('workorders.toasts.updated'), pickLocalized(payload.name, payload.name_ar))
    showEditWorkOrderPopup.value = false
    resetForm()
  } catch (error) {
    applyServerErrors(error)
    toast.error(t('workorders.toasts.updateFailed'), t('validation.fixErrors'))
    console.error('Error updating work order:', error)
  }
}

// Delete a work order
const deleteWorkOrder = async (id: number) => {
  const confirmed = await confirmAction({
    title: t('workorders.deleteTitle'),
    message: t('workorders.deleteMessage'),
    confirmLabel: t('workorders.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = orders.value.findIndex((order) => order.id === id)
  if (index === -1) return
  const removed = orders.value[index]
  orders.value.splice(index, 1) // optimistic removal
  try {
    await axios.delete(`${WORK_ORDERS_ENDPOINT}${id}/`)
    toast.success(t('workorders.toasts.deleted'))
  } catch (error) {
    orders.value.splice(index, 0, removed) // rollback on failure
    toast.error(t('workorders.toasts.deleteFailed'), t('workorders.toasts.tryAgain'))
    console.error('Error deleting work order:', error)
  }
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

const workOrderStatusOptions = [
  'Pending',
  'Released',
  'In Progress',
  'On Hold',
  'Completed',
  'Cancelled',
]

const statusTone = (status?: string): BadgeTone => {
  switch (status) {
    case 'Released':
      return 'accent'
    case 'In Progress':
      return 'info'
    case 'Completed':
      return 'success'
    case 'Pending':
      return 'warning'
    case 'On Hold':
      return 'warning'
    case 'Cancelled':
      return 'danger'
    default:
      return status ? 'neutral' : 'success'
  }
}

const fetchProductionLines = async () => {
  try {
    const response = await axios.get(PRODUCTION_LINES_ENDPOINT)
    productionLines.value = response.data
  } catch (error) {
    toast.error(t('workorders.toasts.linesFailed'))
    console.error('Error fetching production lines:', error)
  }
}

const fetchProductionOrders = async () => {
  try {
    const response = await axios.get(PRODUCTION_ORDERS_ENDPOINT)
    productionOrders.value = response.data
  } catch (error) {
    toast.error(t('workorders.toasts.ordersFailed'))
    console.error('Error fetching production orders:', error)
  }
}

const getProductionOrderName = (id?: number | null) => {
  if (!id) return '—'
  const order = productionOrders.value.find((o) => o.id === id)
  return order ? pickLocalized(order.order_name, order.order_name_ar) : `#${id}`
}

const getProductionLineName = (id?: number | null) => {
  if (!id) return '—'
  const line = productionLines.value.find((l) => l.id === id)
  return line ? pickLocalized(line.line_name, line.line_name_ar) : `#${id}`
}

const findInstruction = (id?: number | string | null) => {
  if (id === undefined || id === null || id === '') return null
  const numericId = typeof id === 'string' ? parseInt(id, 10) : id
  return workInstructions.value.find((instruction) => instruction.id === numericId) ?? null
}

const getInstructionTitle = (id?: number | string | null) => {
  const instruction = findInstruction(id)
  if (instruction) return pickLocalized(instruction.title, instruction.title_ar)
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

const previewTitle = computed(() =>
  pickLocalized(previewInstruction.value?.title, previewInstruction.value?.title_ar),
)

const previewSteps = computed(() => {
  const steps = pickLocalized(
    previewInstruction.value?.task_steps,
    previewInstruction.value?.task_steps_ar,
  )
  if (!steps) return []
  return steps
    .split('\n')
    .map((step) => step.trim())
    .filter((step) => step.length > 0)
})

const previewTools = computed(() =>
  pickLocalized(previewInstruction.value?.tools_required, previewInstruction.value?.tools_required_ar),
)
const previewMaterials = computed(() =>
  pickLocalized(
    previewInstruction.value?.materials_required,
    previewInstruction.value?.materials_required_ar,
  ),
)

const fetchWorkInstructions = async () => {
  try {
    const response = await axios.get(WORK_INSTRUCTIONS_ENDPOINT)
    workInstructions.value = response.data
  } catch (error) {
    toast.error(t('workorders.toasts.instructionsFailed'))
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
