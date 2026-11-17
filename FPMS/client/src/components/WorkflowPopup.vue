<template>
  <div>
    <Popup
      modern
      :embedded="embedded"
      :visible="showWorkflowsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkflowsPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="workflow-search" class="sr-only">Search workflows</label>
            <Search
              class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="workflow-search"
              v-model="searchQuery"
              type="search"
              placeholder="Search by workflow name"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-52">
            <label for="workflow-product-filter" class="sr-only">Filter by product</label>
            <select id="workflow-product-filter" v-model="productFilter" :class="controlClasses">
              <option value="all">All products</option>
              <option v-for="product in products" :key="product.id" :value="String(product.id)">
                {{ product.name }}
              </option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="createWorkflow">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          New workflow
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="workflowsLoading">Loading workflows…</template>
          <template v-else>
            Showing {{ filteredWorkflows.length }} of {{ workflows.length }}
            {{ workflows.length === 1 ? 'workflow' : 'workflows' }}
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
        <Button variant="secondary" size="sm" @click="fetchWorkflows">Retry</Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">Workflow</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">Product</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Stages</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                Duration
              </th>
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
            <SkeletonRows v-if="workflowsLoading" :rows="4" :cols="4" />
            <tr v-else-if="filteredWorkflows.length === 0">
              <td :colspan="canManage ? 5 : 4">
                <EmptyState
                  :icon="ListChecks"
                  :title="hasActiveFilters ? 'No matching workflows' : 'No workflows yet'"
                  :description="
                    hasActiveFilters
                      ? 'Try a different search term or product.'
                      : 'A workflow defines the ordered stages needed to build a product.'
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    Clear filters
                  </Button>
                  <Button v-else-if="canManage" size="sm" @click="createWorkflow">
                    New workflow
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="workflow in filteredWorkflows"
                :key="workflow.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">{{ workflow.name }}</p>
                  <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle">
                    {{ workflow.description || 'No description' }}
                    <span class="lg:hidden"> · {{ productName(workflow.product) }}</span>
                  </p>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                  {{ productName(workflow.product) }}
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ stageCount(workflow) }}
                  {{ stageCount(workflow) === 1 ? 'stage' : 'stages' }}
                </td>
                <td
                  class="hidden px-3 py-3 whitespace-nowrap text-fg-muted min-[1440px]:table-cell"
                >
                  {{ totalDuration(workflow) }}
                </td>
                <td v-if="canManage" class="px-2 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton label="View workflow" size="sm" @click="viewWorkflow(workflow.id)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton label="Edit workflow" size="sm" @click="editWorkflow(workflow.id)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label="Delete workflow"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="deleteWorkflow(workflow)"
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
        <div v-if="workflowsLoading" class="grid gap-3" aria-hidden="true">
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
          v-else-if="filteredWorkflows.length === 0"
          :icon="ListChecks"
          :title="hasActiveFilters ? 'No matching workflows' : 'No workflows yet'"
          :description="
            hasActiveFilters
              ? 'Try a different search term or product.'
              : 'A workflow defines the ordered stages needed to build a product.'
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            Clear filters
          </Button>
          <Button v-else-if="canManage" size="sm" @click="createWorkflow">New workflow</Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="workflow in filteredWorkflows"
            :key="workflow.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">{{ workflow.name }}</p>
                <p class="mt-0.5 truncate text-xs text-fg-subtle">
                  {{ productName(workflow.product) }}
                </p>
              </div>
            </div>

            <p class="mt-2 line-clamp-2 text-xs text-fg-muted">
              {{ workflow.description || 'No description' }}
            </p>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">Stages</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ stageCount(workflow) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Duration</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ totalDuration(workflow) }}</dd>
              </div>
            </dl>

            <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
              <Button variant="secondary" size="sm" @click="viewWorkflow(workflow.id)">View</Button>
              <Button variant="secondary" size="sm" @click="editWorkflow(workflow.id)">Edit</Button>
              <Button variant="danger" size="sm" @click="deleteWorkflow(workflow)">Delete</Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create / edit dialog -->
    <Popup
      modern
      :title="isEditing ? 'Edit workflow' : 'New workflow'"
      size="xl"
      :visible="showFormPopup"
      @update:visible="closeForm"
    >
      <form id="workflow-form" class="space-y-5" novalidate @submit.prevent="saveWorkflow">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Workflow name" html-for="workflow-name" required :error="errors.name">
            <input
              id="workflow-name"
              v-model="form.name"
              type="text"
              maxlength="255"
              placeholder="e.g. Frame assembly"
              :class="controlClasses"
              :aria-invalid="errors.name ? true : undefined"
              @input="clearError('name')"
            />
          </Field>

          <Field
            label="Product"
            html-for="workflow-product"
            required
            :error="errors.product"
            :hint="
              productsLoading
                ? 'Loading products…'
                : products.length
                  ? undefined
                  : 'No products yet — create a product first.'
            "
          >
            <select
              id="workflow-product"
              v-model="form.productId"
              :class="controlClasses"
              :disabled="productsLoading || products.length === 0"
              :aria-invalid="errors.product ? true : undefined"
              @change="clearError('product')"
            >
              <option :value="null" disabled>Select a product</option>
              <option v-for="product in products" :key="product.id" :value="product.id">
                {{ product.name }}{{ product.sku ? ` (${product.sku})` : '' }}
              </option>
            </select>
          </Field>

          <Field
            class="sm:col-span-2"
            label="Description"
            html-for="workflow-description"
            required
            :error="errors.description"
          >
            <textarea
              id="workflow-description"
              v-model="form.description"
              rows="3"
              placeholder="What does this workflow produce?"
              :class="textareaClasses"
              :aria-invalid="errors.description ? true : undefined"
              @input="clearError('description')"
            />
          </Field>
        </div>

        <div
          class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-card border border-line bg-surface-muted/60 px-3 py-2 text-xs text-fg-muted"
        >
          <ListChecks class="size-4 shrink-0 text-fg-subtle" aria-hidden="true" />
          <span>
            {{ form.stages.length }} {{ form.stages.length === 1 ? 'stage' : 'stages' }}
          </span>
          <span aria-hidden="true">·</span>
          <span class="inline-flex items-center gap-1">
            <Clock class="size-3.5" aria-hidden="true" />
            {{ formTotalDuration }}
          </span>
        </div>

        <section>
          <div class="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h3 class="text-sm font-semibold text-fg">Stages</h3>
              <p class="mt-0.5 text-xs text-fg-subtle">
                Ordered steps, each with a duration, work centre and inspection checkpoints.
              </p>
            </div>
            <Button
              v-if="form.stages.length"
              type="button"
              variant="secondary"
              size="sm"
              @click="addStage"
            >
              <template #icon><Plus class="size-4" aria-hidden="true" /></template>
              Add stage
            </Button>
          </div>

          <p
            v-if="errors.stages"
            role="alert"
            class="mt-3 rounded-control border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger"
          >
            {{ errors.stages }}
          </p>

          <div v-if="form.stages.length === 0" class="mt-3">
            <EmptyState
              :icon="ListChecks"
              title="No stages yet"
              description="Add at least one stage so the workflow describes how the product is built."
            >
              <Button variant="secondary" size="sm" @click="addStage">Add stage</Button>
            </EmptyState>
          </div>

          <ul v-else class="mt-3 grid gap-3 lg:grid-cols-2">
            <li
              v-for="(stage, index) in form.stages"
              :key="index"
              class="rounded-card border border-line bg-surface-muted/40 p-3"
            >
              <div class="flex items-center justify-between gap-2">
                <p class="text-xs font-semibold tracking-wide text-fg-muted uppercase">
                  Stage {{ index + 1 }}
                </p>
                <IconButton
                  :label="`Remove stage ${index + 1}`"
                  size="sm"
                  class="text-danger hover:bg-danger-soft hover:text-danger"
                  @click="removeStage(index)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>

              <div class="mt-2 grid grid-cols-2 gap-3">
                <Field
                  class="col-span-2"
                  label="Stage name"
                  :html-for="`stage-name-${index}`"
                  required
                  :error="stageError(index, 'name')"
                >
                  <input
                    :id="`stage-name-${index}`"
                    v-model="stage.name"
                    type="text"
                    maxlength="255"
                    placeholder="e.g. Cut"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'name') ? true : undefined"
                    @input="clearStageError(index, 'name')"
                  />
                </Field>

                <Field
                  class="col-span-2"
                  label="Description"
                  :html-for="`stage-description-${index}`"
                  required
                  :error="stageError(index, 'description')"
                >
                  <input
                    :id="`stage-description-${index}`"
                    v-model="stage.description"
                    type="text"
                    placeholder="What happens during this stage?"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'description') ? true : undefined"
                    @input="clearStageError(index, 'description')"
                  />
                </Field>

                <Field
                  label="Work centre"
                  :html-for="`stage-work-center-${index}`"
                  :error="stageError(index, 'assigned_work_center')"
                >
                  <select
                    :id="`stage-work-center-${index}`"
                    v-model="stage.assignedWorkCenter"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'assigned_work_center') ? true : undefined"
                    @change="clearStageError(index, 'assigned_work_center')"
                  >
                    <option :value="null">Unassigned</option>
                    <option v-for="wc in workCenters" :key="wc.id" :value="wc.id">
                      {{ wc.name }}
                    </option>
                  </select>
                </Field>

                <Field
                  label="Duration (min)"
                  :html-for="`stage-duration-${index}`"
                  required
                  :error="stageError(index, 'duration')"
                >
                  <input
                    :id="`stage-duration-${index}`"
                    v-model.number="stage.duration"
                    type="number"
                    min="1"
                    step="1"
                    inputmode="numeric"
                    placeholder="30"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'duration') ? true : undefined"
                    @input="clearStageError(index, 'duration')"
                  />
                </Field>

                <Field
                  class="col-span-2"
                  label="Work order"
                  :html-for="`stage-work-order-${index}`"
                  :error="stageError(index, 'work_order')"
                  hint="Optional reference shown on the shop floor."
                >
                  <input
                    :id="`stage-work-order-${index}`"
                    v-model="stage.workOrder"
                    type="text"
                    maxlength="255"
                    placeholder="e.g. WO-2401"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'work_order') ? true : undefined"
                    @input="clearStageError(index, 'work_order')"
                  />
                </Field>

                <div class="col-span-2 rounded-control border border-line bg-surface p-3">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <p class="text-xs font-medium text-fg-muted">Inspection checkpoints</p>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      @click="openCheckpointDialog(index)"
                    >
                      <template #icon><Plus class="size-4" aria-hidden="true" /></template>
                      New checkpoint
                    </Button>
                  </div>

                  <p
                    v-if="stageError(index, 'inspection_checkpoints')"
                    class="mt-1 text-xs text-danger"
                  >
                    {{ stageError(index, 'inspection_checkpoints') }}
                  </p>

                  <div v-if="checkpoints.length" class="mt-2 flex flex-wrap gap-1.5">
                    <button
                      v-for="checkpoint in checkpoints"
                      :key="checkpoint.id"
                      type="button"
                      :aria-pressed="stage.inspectionCheckpoints.includes(checkpoint.id)"
                      :title="checkpoint.inspection_criteria"
                      class="inline-flex max-w-full cursor-pointer items-center gap-1 rounded-full border px-2.5 py-1.5 text-xs font-medium transition-colors"
                      :class="
                        stage.inspectionCheckpoints.includes(checkpoint.id)
                          ? 'border-accent/40 bg-accent-soft text-accent'
                          : 'border-line bg-surface text-fg-muted hover:bg-surface-muted hover:text-fg'
                      "
                      @click="toggleCheckpoint(index, checkpoint.id)"
                    >
                      <Check
                        v-if="stage.inspectionCheckpoints.includes(checkpoint.id)"
                        class="size-3.5 shrink-0"
                        aria-hidden="true"
                      />
                      <span class="truncate">{{ checkpoint.checkpoint_name }}</span>
                    </button>
                  </div>
                  <p v-else class="mt-1 text-xs text-fg-subtle">
                    No checkpoints defined yet. Create one to attach it to this stage.
                  </p>
                </div>
              </div>
            </li>
          </ul>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeForm">Cancel</Button>
          <Button type="submit" form="workflow-form" :loading="saving">
            {{ isEditing ? 'Save changes' : 'Create workflow' }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Read-only dialog -->
    <Popup
      modern
      title="Workflow details"
      size="lg"
      :visible="showViewPopup"
      @update:visible="showViewPopup = $event"
    >
      <template v-if="viewing">
        <div class="rounded-card border border-line bg-surface-muted/60 p-4">
          <p class="text-base font-semibold text-fg">{{ viewing.name }}</p>
          <p class="mt-1 text-sm text-fg-muted">{{ viewing.description || 'No description' }}</p>
        </div>

        <dl class="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Product</dt>
            <dd class="mt-1 text-sm text-fg">{{ productName(viewing.product) }}</dd>
          </div>
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">Stages</dt>
            <dd class="mt-1 text-sm text-fg">{{ stageCount(viewing) }}</dd>
          </div>
          <div class="col-span-2 sm:col-span-1">
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              Total duration
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ totalDuration(viewing) }}</dd>
          </div>
        </dl>

        <div v-if="(viewing.stages ?? []).length === 0" class="mt-4">
          <EmptyState
            :icon="ListChecks"
            title="No stages"
            description="This workflow does not define any stages yet."
          />
        </div>

        <!-- Desktop stages -->
        <div
          v-else
          class="mt-4 hidden overflow-hidden rounded-card border border-line md:block"
        >
          <table class="w-full table-fixed text-left text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2 font-semibold">Stage</th>
                <th scope="col" class="w-40 px-3 py-2 font-semibold">Work centre</th>
                <th scope="col" class="w-28 px-3 py-2 text-right font-semibold">Duration</th>
                <th scope="col" class="hidden w-64 px-3 py-2 font-semibold lg:table-cell">
                  Checkpoints
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="(stage, index) in viewing.stages" :key="index">
                <td class="px-3 py-2.5">
                  <p class="font-medium text-fg">{{ stage.name }}</p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    {{ stage.description }}
                    <span v-if="stage.work_order"> · {{ stage.work_order }}</span>
                  </p>
                </td>
                <td class="px-3 py-2.5 text-fg-muted">
                  {{ workCenterName(stage.assigned_work_center) }}
                </td>
                <td class="px-3 py-2.5 text-right text-fg-muted tabular-nums">
                  {{ stage.duration }} min
                </td>
                <td class="hidden px-3 py-2.5 lg:table-cell">
                  <ul v-if="(stage.inspection_checkpoints ?? []).length" class="space-y-0.5">
                    <li
                      v-for="cpId in stage.inspection_checkpoints"
                      :key="cpId"
                      class="truncate text-xs text-fg-muted"
                    >
                      {{ checkpointName(cpId) }}
                    </li>
                  </ul>
                  <span v-else class="text-xs text-fg-subtle">None</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Mobile stages -->
        <ul v-if="(viewing.stages ?? []).length" class="mt-4 grid gap-3 md:hidden">
          <li
            v-for="(stage, index) in viewing.stages"
            :key="index"
            class="rounded-card border border-line bg-surface p-3"
          >
            <div class="flex items-start justify-between gap-3">
              <p class="text-sm font-semibold text-fg">
                <span class="text-fg-subtle">{{ index + 1 }}.</span> {{ stage.name }}
              </p>
              <p class="shrink-0 text-xs font-medium text-fg-muted tabular-nums">
                {{ stage.duration }} min
              </p>
            </div>
            <p class="mt-1 text-xs text-fg-muted">{{ stage.description }}</p>
            <p class="mt-1 text-xs text-fg-subtle">
              {{ workCenterName(stage.assigned_work_center) }}
              <template v-if="stage.work_order"> · {{ stage.work_order }}</template>
            </p>
            <ul
              v-if="(stage.inspection_checkpoints ?? []).length"
              class="mt-2 flex flex-wrap gap-1"
            >
              <li
                v-for="cpId in stage.inspection_checkpoints"
                :key="cpId"
                class="rounded-full bg-surface-muted px-2 py-0.5 text-xs text-fg-muted"
              >
                {{ checkpointName(cpId) }}
              </li>
            </ul>
          </li>
        </ul>
      </template>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showViewPopup = false">Close</Button>
        </div>
      </template>
    </Popup>

    <!-- New inspection checkpoint -->
    <Popup
      modern
      title="New inspection checkpoint"
      size="md"
      :visible="showCheckpointDialog"
      @update:visible="closeCheckpointDialog"
    >
      <form id="checkpoint-form" class="space-y-4" novalidate @submit.prevent="saveCheckpoint">
        <p
          v-if="checkpointTarget !== null"
          class="rounded-control border border-line bg-surface-muted/60 px-3 py-2 text-xs text-fg-muted"
        >
          It will be attached to
          <span class="font-medium text-fg">
            stage {{ checkpointTarget + 1 }}
            <template v-if="form.stages[checkpointTarget]?.name">
              · {{ form.stages[checkpointTarget]?.name }}
            </template>
          </span>
          when you save the workflow.
        </p>

        <Field
          label="Checkpoint name"
          html-for="checkpoint-name"
          required
          :error="checkpointErrors.checkpoint_name"
        >
          <input
            id="checkpoint-name"
            v-model="checkpointDraft.name"
            type="text"
            maxlength="255"
            placeholder="e.g. Weld seam inspection"
            :class="controlClasses"
            :aria-invalid="checkpointErrors.checkpoint_name ? true : undefined"
            @input="clearCheckpointError('checkpoint_name')"
          />
        </Field>

        <Field
          label="Inspection criteria"
          html-for="checkpoint-criteria"
          required
          :error="checkpointErrors.inspection_criteria"
        >
          <textarea
            id="checkpoint-criteria"
            v-model="checkpointDraft.criteria"
            rows="3"
            placeholder="What must be checked and what counts as a pass?"
            :class="textareaClasses"
            :aria-invalid="checkpointErrors.inspection_criteria ? true : undefined"
            @input="clearCheckpointError('inspection_criteria')"
          />
        </Field>

        <Field
          label="Tools / equipment required"
          html-for="checkpoint-tools"
          required
          :error="checkpointErrors.tools_equipment_required"
        >
          <input
            id="checkpoint-tools"
            v-model="checkpointDraft.tools"
            type="text"
            placeholder="e.g. Calliper, magnifier"
            :class="controlClasses"
            :aria-invalid="checkpointErrors.tools_equipment_required ? true : undefined"
            @input="clearCheckpointError('tools_equipment_required')"
          />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="checkpointSaving" @click="closeCheckpointDialog">
            Cancel
          </Button>
          <Button type="submit" form="checkpoint-form" :loading="checkpointSaving">
            Create checkpoint
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import axios from 'axios'
import {
  Check,
  CircleAlert,
  Clock,
  Eye,
  ListChecks,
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
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'

const WORKFLOWS_URL = `${baseApiUrl}/workflows/`
const CHECKPOINTS_URL = `${baseApiUrl}/inspection-checkpoints/`

interface ProductRow {
  id: number
  name: string
  sku?: string
}

interface WorkCenterRow {
  id: number
  name: string
}

interface CheckpointRow {
  id: number
  checkpoint_name: string
  inspection_criteria: string
  tools_equipment_required: string
}

interface StageRow {
  id?: number
  name: string
  description: string
  assigned_work_center: number | null
  work_order: string
  duration: number
  inspection_checkpoints: number[]
}

interface WorkflowRow {
  id: number
  name: string
  description: string
  product: number | null
  assigned_work_center: number | null
  stages: StageRow[]
}

interface StageDraft {
  name: string
  description: string
  assignedWorkCenter: number | null
  duration: number | string
  workOrder: string
  inspectionCheckpoints: number[]
}

interface WorkflowForm {
  id: number | null
  name: string
  description: string
  productId: number | null
  stages: StageDraft[]
}

defineProps<{
  showWorkflowsPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits(['update:showWorkflowsPopup'])

const userStore = useUserStore()
const canManage = computed(() => userStore.user?.role === 'Production Manager')

const workflows = ref<WorkflowRow[]>([])
const workflowsLoading = ref(false)
const listError = ref('')

const products = ref<ProductRow[]>([])
const productsLoading = ref(false)
const workCenters = ref<WorkCenterRow[]>([])
const checkpoints = ref<CheckpointRow[]>([])

const searchQuery = ref('')
const productFilter = ref('all')

const showFormPopup = ref(false)
const showViewPopup = ref(false)
const viewing = ref<WorkflowRow | null>(null)

const saving = ref(false)
const errors = ref<Record<string, string>>({})
const stageErrors = ref<Record<string, string>>({})

const showCheckpointDialog = ref(false)
const checkpointSaving = ref(false)
const checkpointTarget = ref<number | null>(null)
const checkpointErrors = ref<Record<string, string>>({})
const checkpointDraft = ref({ name: '', criteria: '', tools: '' })

const emptyForm = (): WorkflowForm => ({
  id: null,
  name: '',
  description: '',
  productId: null,
  stages: [],
})

const form = ref<WorkflowForm>(emptyForm())
const isEditing = computed(() => form.value.id !== null)

const hasActiveFilters = computed(
  () => searchQuery.value.trim() !== '' || productFilter.value !== 'all',
)

const filteredWorkflows = computed(() =>
  workflows.value.filter((workflow) => {
    const query = searchQuery.value.trim().toLowerCase()
    const matchesSearch =
      query === '' ||
      (workflow.name ?? '').toLowerCase().includes(query) ||
      (workflow.description ?? '').toLowerCase().includes(query)
    const matchesProduct =
      productFilter.value === 'all' || String(workflow.product) === productFilter.value
    return matchesSearch && matchesProduct
  }),
)

const stageError = (index: number, field: string) => stageErrors.value[`${index}-${field}`]

const clearError = (field: string) => {
  delete errors.value[field]
}

const clearStageError = (index: number, field: string) => {
  delete stageErrors.value[`${index}-${field}`]
}

const clearCheckpointError = (field: string) => {
  delete checkpointErrors.value[field]
}

const productName = (productId: number | null | undefined) => {
  const product = products.value.find((item) => item.id === Number(productId))
  return product ? product.name : '—'
}

const workCenterName = (workCenterId: number | null | undefined) => {
  if (workCenterId === null || workCenterId === undefined) return 'Unassigned'
  const workCenter = workCenters.value.find((item) => item.id === Number(workCenterId))
  return workCenter ? workCenter.name : '—'
}

const checkpointName = (checkpointId: number) => {
  const checkpoint = checkpoints.value.find((item) => item.id === Number(checkpointId))
  return checkpoint ? checkpoint.checkpoint_name : `Checkpoint #${checkpointId}`
}

const stageCount = (workflow: WorkflowRow) => workflow.stages?.length ?? 0

const stageMinutes = (stages: StageRow[] | StageDraft[]) =>
  stages.reduce((total, stage) => total + (Number(stage.duration) || 0), 0)

const formatMinutes = (minutes: number) => {
  if (minutes <= 0) return '0 min'
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours === 0) return `${rest} min`
  if (rest === 0) return `${hours} h`
  return `${hours} h ${rest} min`
}

const totalDuration = (workflow: WorkflowRow) =>
  formatMinutes(stageMinutes(workflow.stages ?? []))

const formTotalDuration = computed(() => formatMinutes(stageMinutes(form.value.stages)))

const fetchWorkflows = async () => {
  workflowsLoading.value = true
  listError.value = ''
  try {
    const { data } = await axios.get(WORKFLOWS_URL)
    workflows.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching workflows:', error)
    listError.value = 'Failed to load workflows.'
  } finally {
    workflowsLoading.value = false
  }
}

const fetchProducts = async () => {
  productsLoading.value = true
  try {
    const { data } = await axios.get(`${baseApiUrl}/products/`)
    products.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching products:', error)
  } finally {
    productsLoading.value = false
  }
}

const fetchWorkCenters = async () => {
  try {
    const { data } = await axios.get(`${baseApiUrl}/workcentre/workcenters/`)
    workCenters.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching work centers:', error)
  }
}

const fetchCheckpoints = async () => {
  try {
    const { data } = await axios.get(CHECKPOINTS_URL)
    checkpoints.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching inspection checkpoints:', error)
  }
}

const fetchWorkflowById = async (id: number): Promise<WorkflowRow | null> => {
  try {
    const { data } = await axios.get(`${WORKFLOWS_URL}${id}/`)
    return data as WorkflowRow
  } catch (error) {
    console.error(`Error fetching workflow ${id}:`, error)
    toast.error('Could not load the workflow', 'Please try again.')
    return null
  }
}

const toForm = (workflow: WorkflowRow): WorkflowForm => ({
  id: workflow.id,
  name: workflow.name,
  description: workflow.description ?? '',
  productId: workflow.product ?? null,
  stages: (workflow.stages ?? []).map((stage) => ({
    name: stage.name,
    description: stage.description ?? '',
    assignedWorkCenter: stage.assigned_work_center ?? null,
    duration: stage.duration,
    workOrder: stage.work_order ?? '',
    inspectionCheckpoints: [...(stage.inspection_checkpoints ?? [])],
  })),
})

const resetForm = () => {
  form.value = emptyForm()
  errors.value = {}
  stageErrors.value = {}
}

const clearFilters = () => {
  searchQuery.value = ''
  productFilter.value = 'all'
}

const createWorkflow = () => {
  resetForm()
  showFormPopup.value = true
}

const closeForm = () => {
  showFormPopup.value = false
  errors.value = {}
  stageErrors.value = {}
}

const editWorkflow = async (id: number) => {
  const workflow = await fetchWorkflowById(id)
  if (!workflow) return
  form.value = toForm(workflow)
  errors.value = {}
  stageErrors.value = {}
  showFormPopup.value = true
}

const viewWorkflow = async (id: number) => {
  const workflow = await fetchWorkflowById(id)
  if (!workflow) return
  viewing.value = workflow
  showViewPopup.value = true
}

const addStage = () => {
  clearError('stages')
  form.value.stages.push({
    name: '',
    description: '',
    assignedWorkCenter: null,
    duration: '',
    workOrder: '',
    inspectionCheckpoints: [],
  })
}

const removeStage = (index: number) => {
  form.value.stages.splice(index, 1)
  stageErrors.value = {}
  clearError('stages')
}

const toggleCheckpoint = (stageIndex: number, checkpointId: number) => {
  const stage = form.value.stages[stageIndex]
  if (!stage) return
  clearStageError(stageIndex, 'inspection_checkpoints')
  const at = stage.inspectionCheckpoints.indexOf(checkpointId)
  if (at === -1) {
    stage.inspectionCheckpoints.push(checkpointId)
  } else {
    stage.inspectionCheckpoints.splice(at, 1)
  }
}

const openCheckpointDialog = (stageIndex: number) => {
  checkpointTarget.value = stageIndex
  checkpointDraft.value = { name: '', criteria: '', tools: '' }
  checkpointErrors.value = {}
  showCheckpointDialog.value = true
}

const closeCheckpointDialog = () => {
  showCheckpointDialog.value = false
  checkpointTarget.value = null
  checkpointErrors.value = {}
}

const validateCheckpoint = () => {
  checkpointErrors.value = {}
  if (!checkpointDraft.value.name.trim()) {
    checkpointErrors.value.checkpoint_name = 'Checkpoint name is required'
  }
  if (!checkpointDraft.value.criteria.trim()) {
    checkpointErrors.value.inspection_criteria = 'Inspection criteria is required'
  }
  if (!checkpointDraft.value.tools.trim()) {
    checkpointErrors.value.tools_equipment_required = 'Tools or equipment is required'
  }
  return Object.keys(checkpointErrors.value).length === 0
}

const saveCheckpoint = async () => {
  if (checkpointSaving.value || !validateCheckpoint()) return

  checkpointSaving.value = true
  try {
    const { data } = await axios.post(CHECKPOINTS_URL, {
      checkpoint_name: checkpointDraft.value.name.trim(),
      inspection_criteria: checkpointDraft.value.criteria.trim(),
      tools_equipment_required: checkpointDraft.value.tools.trim(),
    })
    const created = data as CheckpointRow
    checkpoints.value.push(created)

    const target = checkpointTarget.value
    if (target !== null) {
      const stage = form.value.stages[target]
      if (stage && !stage.inspectionCheckpoints.includes(created.id)) {
        stage.inspectionCheckpoints.push(created.id)
      }
    }

    toast.success('Checkpoint created', created.checkpoint_name)
    closeCheckpointDialog()
  } catch (error: any) {
    console.error('Error saving inspection checkpoint:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
        checkpointErrors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
    }
    toast.error('Could not create the checkpoint', 'Please check the highlighted fields.')
  } finally {
    checkpointSaving.value = false
  }
}

const validate = () => {
  errors.value = {}
  stageErrors.value = {}
  let isValid = true

  if (!form.value.name.trim()) {
    errors.value.name = 'Workflow name is required'
    isValid = false
  }

  if (form.value.productId === null) {
    errors.value.product = 'Select a product'
    isValid = false
  }

  if (!form.value.description.trim()) {
    errors.value.description = 'Description is required'
    isValid = false
  }

  if (form.value.stages.length === 0) {
    errors.value.stages = 'Add at least one stage to this workflow.'
    isValid = false
  }

  form.value.stages.forEach((stage, index) => {
    if (!stage.name.trim()) {
      stageErrors.value[`${index}-name`] = 'Stage name is required'
      isValid = false
    }
    if (!stage.description.trim()) {
      stageErrors.value[`${index}-description`] = 'Description is required'
      isValid = false
    }
    const duration = Number(stage.duration)
    if (!Number.isFinite(duration) || duration < 1) {
      stageErrors.value[`${index}-duration`] = 'At least 1 minute'
      isValid = false
    } else if (!Number.isInteger(duration)) {
      stageErrors.value[`${index}-duration`] = 'Use whole minutes'
      isValid = false
    }
  })

  if (!isValid) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
  }

  return isValid
}

const saveWorkflow = async () => {
  if (saving.value || !validate()) return

  const payload = {
    name: form.value.name.trim(),
    description: form.value.description.trim(),
    product_id: form.value.productId,
    assigned_work_center: form.value.stages[0]?.assignedWorkCenter ?? null,
    stages: form.value.stages.map((stage) => ({
      name: stage.name.trim(),
      description: stage.description.trim(),
      assigned_work_center: stage.assignedWorkCenter ?? null,
      work_order: stage.workOrder.trim(),
      duration: Number(stage.duration),
      inspection_checkpoints: stage.inspectionCheckpoints,
    })),
  }

  saving.value = true
  try {
    if (form.value.id) {
      const { data } = await axios.put(`${WORKFLOWS_URL}${form.value.id}/`, payload)
      const index = workflows.value.findIndex((workflow) => workflow.id === form.value.id)
      if (index !== -1) {
        workflows.value[index] = data as WorkflowRow
      }
      toast.success('Workflow updated', payload.name)
    } else {
      const { data } = await axios.post(WORKFLOWS_URL, payload)
      workflows.value.push(data as WorkflowRow)
      toast.success('Workflow created', payload.name)
    }
    closeForm()
  } catch (error: any) {
    console.error('Error saving workflow:', error)
    applyApiErrors(error?.response?.data)
    toast.error('Could not save the workflow', 'Please check the highlighted fields.')
  } finally {
    saving.value = false
  }
}

const applyApiErrors = (data: unknown) => {
  errors.value = {}
  stageErrors.value = {}
  if (!data || typeof data !== 'object') return

  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    if (field === 'stages' && Array.isArray(value)) {
      value.forEach((entry, index) => {
        if (!entry || typeof entry !== 'object') return
        for (const [key, message] of Object.entries(entry as Record<string, unknown>)) {
          stageErrors.value[`${index}-${key}`] = Array.isArray(message)
            ? message.join(' ')
            : String(message)
        }
      })
      continue
    }
    if (field === 'product_id') {
      errors.value.product = Array.isArray(value) ? value.join(' ') : String(value)
      continue
    }
    errors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const deleteWorkflow = async (workflow: WorkflowRow) => {
  const count = stageCount(workflow)
  const confirmed = await confirmAction({
    title: 'Delete workflow?',
    message: `${workflow.name} and its ${count} ${count === 1 ? 'stage' : 'stages'} will be removed permanently.`,
    confirmLabel: 'Delete workflow',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = workflows.value.findIndex((row) => row.id === workflow.id)
  if (index === -1) return

  const removed = workflows.value[index]
  workflows.value.splice(index, 1)

  try {
    await axios.delete(`${WORKFLOWS_URL}${workflow.id}/`)
    toast.success('Workflow deleted', workflow.name)
  } catch (error) {
    console.error(`Error deleting workflow ${workflow.id}:`, error)
    if (removed) workflows.value.splice(index, 0, removed)
    toast.error('Could not delete the workflow', 'The workflow was restored — please try again.')
  }
}

onMounted(() => {
  fetchWorkflows()
  fetchProducts()
  fetchWorkCenters()
  fetchCheckpoints()
})
</script>
