<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showWorkflowsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showWorkflowsPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="workflow-search" class="sr-only">{{ t('workflows.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="workflow-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('workflows.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-52">
            <label for="workflow-product-filter" class="sr-only">{{ t('workflows.filterProduct') }}</label>
            <select id="workflow-product-filter" v-model="productFilter" :class="controlClasses">
              <option value="all">{{ t('workflows.allProducts') }}</option>
              <option v-for="product in products" :key="product.id" :value="String(product.id)">
                {{ pickLocalized(product.name, product.name_ar) }}
              </option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="createWorkflow">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('workflows.new') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="workflowsLoading">{{ t('workflows.loading') }}</template>
          <template v-else>
            {{
              t(
                'workflows.showing',
                { shown: filteredWorkflows.length, total: workflows.length },
                workflows.length,
              )
            }}
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('workflows.clearFilters') }}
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
        <Button variant="secondary" size="sm" @click="fetchWorkflows">
          {{ t('workflows.retry') }}
        </Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('workflows.columns.workflow') }}</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                {{ t('workflows.columns.product') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                {{ t('workflows.columns.stages') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                {{ t('workflows.columns.duration') }}
              </th>
              <th
                v-if="canManage"
                scope="col"
                class="px-2 py-2.5 text-end font-semibold xl:px-3"
              >
                {{ t('workflows.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="workflowsLoading" :rows="4" :cols="4" />
            <tr v-else-if="filteredWorkflows.length === 0">
              <td :colspan="canManage ? 5 : 4">
                <EmptyState
                  :icon="ListChecks"
                  :title="
                    hasActiveFilters ? t('workflows.emptyMatchTitle') : t('workflows.emptyTitle')
                  "
                  :description="
                    hasActiveFilters ? t('workflows.emptyMatchHint') : t('workflows.emptyHint')
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    {{ t('workflows.clearFilters') }}
                  </Button>
                  <Button v-else-if="canManage" size="sm" @click="createWorkflow">
                    {{ t('workflows.new') }}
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
                  <p class="font-medium text-fg">
                    <LocalizedText :en="workflow.name" :ar="workflow.name_ar" />
                  </p>
                  <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle">
                    <LocalizedText
                      v-if="workflow.description || workflow.description_ar"
                      :en="workflow.description"
                      :ar="workflow.description_ar"
                    />
                    <span v-else>{{ t('workflows.noDescription') }}</span>
                    <span class="lg:hidden"> · {{ productName(workflow.product) }}</span>
                  </p>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                  {{ productName(workflow.product) }}
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{
                    t('workflows.stageCount', { count: stageCount(workflow) }, stageCount(workflow))
                  }}
                </td>
                <td
                  class="hidden px-3 py-3 whitespace-nowrap text-fg-muted min-[1440px]:table-cell"
                >
                  {{ totalDuration(workflow) }}
                </td>
                <td v-if="canManage" class="px-2 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('workflows.view')" size="sm" @click="viewWorkflow(workflow.id)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton :label="t('workflows.edit')" size="sm" @click="editWorkflow(workflow.id)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('workflows.delete')"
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
          :title="hasActiveFilters ? t('workflows.emptyMatchTitle') : t('workflows.emptyTitle')"
          :description="
            hasActiveFilters ? t('workflows.emptyMatchHint') : t('workflows.emptyHint')
          "
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            {{ t('workflows.clearFilters') }}
          </Button>
          <Button v-else-if="canManage" size="sm" @click="createWorkflow">
            {{ t('workflows.new') }}
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="workflow in filteredWorkflows"
            :key="workflow.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="workflow.name" :ar="workflow.name_ar" />
                </p>
                <p class="mt-0.5 truncate text-xs text-fg-subtle">
                  {{ productName(workflow.product) }}
                </p>
              </div>
            </div>

            <p class="mt-2 line-clamp-2 text-xs text-fg-muted">
              <LocalizedText
                v-if="workflow.description || workflow.description_ar"
                :en="workflow.description"
                :ar="workflow.description_ar"
              />
              <span v-else>{{ t('workflows.noDescription') }}</span>
            </p>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('workflows.columns.stages') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ stageCount(workflow) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('workflows.columns.duration') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ totalDuration(workflow) }}</dd>
              </div>
            </dl>

            <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
              <Button variant="secondary" size="sm" @click="viewWorkflow(workflow.id)">
                {{ t('actions.view') }}
              </Button>
              <Button variant="secondary" size="sm" @click="editWorkflow(workflow.id)">
                {{ t('actions.edit') }}
              </Button>
              <Button variant="danger" size="sm" @click="deleteWorkflow(workflow)">
                {{ t('actions.delete') }}
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create / edit dialog -->
    <Popup
      :title="isEditing ? t('workflows.editTitle') : t('workflows.createTitle')"
      size="xl"
      :visible="showFormPopup"
      @update:visible="closeForm"
    >
      <form id="workflow-form" class="space-y-5" novalidate @submit.prevent="saveWorkflow">
        <div class="grid gap-4 sm:grid-cols-2">
          <BilingualField
            class="sm:col-span-2"
            v-model="form.name"
            :ar="form.nameAr"
            :label="t('workflows.fields.name')"
            required
            :placeholder="t('workflows.placeholders.name')"
            :error="errors.name"
          />

          <Field
            :label="t('workflows.fields.product')"
            html-for="workflow-product"
            required
            :error="errors.product"
            :hint="
              productsLoading
                ? t('workflows.hints.loadingProducts')
                : products.length
                  ? undefined
                  : t('workflows.hints.noProducts')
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
              <option :value="null" disabled>{{ t('workflows.placeholders.product') }}</option>
              <option v-for="product in products" :key="product.id" :value="product.id">
                {{ pickLocalized(product.name, product.name_ar)
                }}{{ product.sku ? ` (${product.sku})` : '' }}
              </option>
            </select>
          </Field>

          <TranslationTabs
            class="sm:col-span-2"
            id="workflow-description"
            v-model="form.description"
            :ar="form.descriptionAr"
            :label="t('workflows.fields.description')"
            :placeholder="t('workflows.placeholders.description')"
            :error="errors.description"
            :rows="3"
          />
        </div>

        <div
          class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-card border border-line bg-surface-muted/60 px-3 py-2 text-xs text-fg-muted"
        >
          <ListChecks class="size-4 shrink-0 text-fg-subtle" aria-hidden="true" />
          <span>
            {{ t('workflows.stageCount', { count: form.stages.length }, form.stages.length) }}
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
              <h3 class="text-sm font-semibold text-fg">{{ t('workflows.stagesSection.title') }}</h3>
              <p class="mt-0.5 text-xs text-fg-subtle">
                {{ t('workflows.stagesSection.hint') }}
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
              {{ t('workflows.stagesSection.add') }}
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
              :title="t('workflows.stagesSection.emptyTitle')"
              :description="t('workflows.stagesSection.emptyHint')"
            >
              <Button variant="secondary" size="sm" @click="addStage">
                {{ t('workflows.stagesSection.add') }}
              </Button>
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
                  {{ t('workflows.stagesSection.item', { index: index + 1 }) }}
                </p>
                <IconButton
                  :label="t('workflows.stagesSection.remove', { index: index + 1 })"
                  size="sm"
                  class="text-danger hover:bg-danger-soft hover:text-danger"
                  @click="removeStage(index)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>

              <div class="mt-2 grid grid-cols-2 gap-3">
                <BilingualField
                  class="col-span-2"
                  :id="`stage-name-${index}`"
                  v-model="stage.name"
                  :ar="stage.nameAr"
                  :label="t('workflows.fields.stageName')"
                  required
                  :placeholder="t('workflows.placeholders.stageName')"
                  :error="stageError(index, 'name')"
                />

                <TranslationTabs
                  class="col-span-2"
                  :id="`stage-description-${index}`"
                  v-model="stage.description"
                  :ar="stage.descriptionAr"
                  :label="t('workflows.fields.stageDescription')"
                  :placeholder="t('workflows.placeholders.stageDescription')"
                  :error="stageError(index, 'description')"
                  :rows="2"
                />

                <Field
                  :label="t('workflows.fields.workCentre')"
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
                    <option :value="null">{{ t('workflows.unassigned') }}</option>
                    <option v-for="wc in workCenters" :key="wc.id" :value="wc.id">
                      {{ pickLocalized(wc.name, wc.name_ar) }}
                    </option>
                  </select>
                </Field>

                <Field
                  :label="t('workflows.fields.duration')"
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
                    :placeholder="t('workflows.placeholders.duration')"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'duration') ? true : undefined"
                    @input="clearStageError(index, 'duration')"
                  />
                </Field>

                <Field
                  class="col-span-2"
                  :label="t('workflows.fields.workOrder')"
                  :html-for="`stage-work-order-${index}`"
                  :error="stageError(index, 'work_order')"
                  :hint="t('workflows.hints.workOrder')"
                >
                  <input
                    :id="`stage-work-order-${index}`"
                    v-model="stage.workOrder"
                    type="text"
                    maxlength="255"
                    :placeholder="t('workflows.placeholders.workOrder')"
                    :class="controlClasses"
                    :aria-invalid="stageError(index, 'work_order') ? true : undefined"
                    @input="clearStageError(index, 'work_order')"
                  />
                </Field>

                <div class="col-span-2 rounded-control border border-line bg-surface p-3">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <p class="text-xs font-medium text-fg-muted">
                      {{ t('workflows.checkpoints.title') }}
                    </p>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      @click="openCheckpointDialog(index)"
                    >
                      <template #icon><Plus class="size-4" aria-hidden="true" /></template>
                      {{ t('workflows.checkpoints.new') }}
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
                      <span class="truncate">
                        {{ pickLocalized(checkpoint.checkpoint_name, checkpoint.checkpoint_name_ar) }}
                      </span>
                    </button>
                  </div>
                  <p v-else class="mt-1 text-xs text-fg-subtle">
                    {{ t('workflows.checkpoints.notDefined') }}
                  </p>
                </div>
              </div>
            </li>
          </ul>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeForm">
            {{ t('workflows.cancel') }}
          </Button>
          <Button type="submit" form="workflow-form" :loading="saving">
            {{ isEditing ? t('workflows.saveChanges') : t('workflows.create') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Read-only dialog -->
    <Popup
      :title="t('workflows.viewTitle')"
      size="lg"
      :visible="showViewPopup"
      @update:visible="showViewPopup = $event"
    >
      <template v-if="viewing">
        <div class="rounded-card border border-line bg-surface-muted/60 p-4">
          <p class="text-base font-semibold text-fg">
            <LocalizedText :en="viewing.name" :ar="viewing.name_ar" />
          </p>
          <p class="mt-1 text-sm text-fg-muted">
            <LocalizedText
              v-if="viewing.description || viewing.description_ar"
              :en="viewing.description"
              :ar="viewing.description_ar"
            />
            <span v-else>{{ t('workflows.noDescription') }}</span>
          </p>
        </div>

        <dl class="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              {{ t('workflows.columns.product') }}
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ productName(viewing.product) }}</dd>
          </div>
          <div>
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              {{ t('workflows.columns.stages') }}
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ stageCount(viewing) }}</dd>
          </div>
          <div class="col-span-2 sm:col-span-1">
            <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
              {{ t('workflows.totalDuration') }}
            </dt>
            <dd class="mt-1 text-sm text-fg">{{ totalDuration(viewing) }}</dd>
          </div>
        </dl>

        <div v-if="(viewing.stages ?? []).length === 0" class="mt-4">
          <EmptyState
            :icon="ListChecks"
            :title="t('workflows.noStagesTitle')"
            :description="t('workflows.noStagesHint')"
          />
        </div>

        <!-- Desktop stages -->
        <div
          v-else
          class="mt-4 hidden overflow-hidden rounded-card border border-line md:block"
        >
          <table class="w-full table-fixed text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2 font-semibold">{{ t('workflows.columns.stages') }}</th>
                <th scope="col" class="w-40 px-3 py-2 font-semibold">
                  {{ t('workflows.fields.workCentre') }}
                </th>
                <th scope="col" class="w-28 px-3 py-2 text-end font-semibold">
                  {{ t('workflows.columns.duration') }}
                </th>
                <th scope="col" class="hidden w-64 px-3 py-2 font-semibold lg:table-cell">
                  {{ t('workflows.checkpoints.title') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="(stage, index) in viewing.stages" :key="index">
                <td class="px-3 py-2.5">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="stage.name" :ar="stage.name_ar" />
                  </p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    <LocalizedText :en="stage.description" :ar="stage.description_ar" />
                    <span v-if="stage.work_order"> · {{ stage.work_order }}</span>
                  </p>
                </td>
                <td class="px-3 py-2.5 text-fg-muted">
                  {{ workCenterName(stage.assigned_work_center) }}
                </td>
                <td class="px-3 py-2.5 text-end text-fg-muted tabular-nums">
                  {{ t('workflows.duration.minutes', { count: stage.duration }) }}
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
                  <span v-else class="text-xs text-fg-subtle">{{ t('workflows.checkpoints.none') }}</span>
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
                <span class="text-fg-subtle">{{ index + 1 }}.</span>
                <LocalizedText :en="stage.name" :ar="stage.name_ar" />
              </p>
              <p class="shrink-0 text-xs font-medium text-fg-muted tabular-nums">
                {{ t('workflows.duration.minutes', { count: stage.duration }) }}
              </p>
            </div>
            <p class="mt-1 text-xs text-fg-muted">
              <LocalizedText :en="stage.description" :ar="stage.description_ar" />
            </p>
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
          <Button variant="secondary" @click="showViewPopup = false">
            {{ t('workflows.close') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- New inspection checkpoint -->
    <Popup
      :title="t('workflows.newCheckpointTitle')"
      size="md"
      :visible="showCheckpointDialog"
      @update:visible="closeCheckpointDialog"
    >
      <form id="checkpoint-form" class="space-y-4" novalidate @submit.prevent="saveCheckpoint">
        <p
          v-if="checkpointTarget !== null"
          class="rounded-control border border-line bg-surface-muted/60 px-3 py-2 text-xs text-fg-muted"
        >
          <template v-if="form.stages[checkpointTarget]?.name">
            {{
              t('workflows.attachedTo', {
                stage: checkpointTarget + 1,
                name: form.stages[checkpointTarget]?.name,
              })
            }}
          </template>
          <template v-else>
            {{ t('workflows.attachedToNoName', { stage: checkpointTarget + 1 }) }}
          </template>
        </p>

        <BilingualField
          id="checkpoint-name"
          v-model="checkpointDraft.name"
          :ar="checkpointDraft.nameAr"
          :label="t('workflows.checkpointFields.name')"
          required
          :placeholder="t('workflows.placeholders.checkpointName')"
          :error="checkpointErrors.checkpoint_name"
        />

        <TranslationTabs
          id="checkpoint-criteria"
          v-model="checkpointDraft.criteria"
          :ar="checkpointDraft.criteriaAr"
          :label="t('workflows.checkpointFields.criteria')"
          :placeholder="t('workflows.placeholders.criteria')"
          :error="checkpointErrors.inspection_criteria"
          :rows="3"
        />

        <BilingualField
          id="checkpoint-tools"
          v-model="checkpointDraft.tools"
          :ar="checkpointDraft.toolsAr"
          :label="t('workflows.checkpointFields.tools')"
          required
          :placeholder="t('workflows.placeholders.tools')"
          :error="checkpointErrors.tools_equipment_required"
        />
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="checkpointSaving" @click="closeCheckpointDialog">
            {{ t('workflows.cancel') }}
          </Button>
          <Button type="submit" form="checkpoint-form" :loading="checkpointSaving">
            {{ t('workflows.createCheckpoint') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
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
import BilingualField from '@/ui/BilingualField.vue'
import TranslationTabs from '@/ui/TranslationTabs.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

const { t } = useI18n()

const WORKFLOWS_URL = `${baseApiUrl}/workflows/`
const CHECKPOINTS_URL = `${baseApiUrl}/inspection-checkpoints/`

interface ProductRow {
  id: number
  name: string
  name_ar?: string
  sku?: string
}

interface WorkCenterRow {
  id: number
  name: string
  name_ar?: string
}

interface CheckpointRow {
  id: number
  checkpoint_name: string
  checkpoint_name_ar?: string
  inspection_criteria: string
  inspection_criteria_ar?: string
  tools_equipment_required: string
  tools_equipment_required_ar?: string
}

interface StageRow {
  id?: number
  name: string
  name_ar?: string
  description: string
  description_ar?: string
  assigned_work_center: number | null
  work_order: string
  duration: number
  inspection_checkpoints: number[]
}

interface WorkflowRow {
  id: number
  name: string
  name_ar?: string
  description: string
  description_ar?: string
  product: number | null
  assigned_work_center: number | null
  stages: StageRow[]
}

interface StageDraft {
  name: string
  nameAr: string
  description: string
  descriptionAr: string
  assignedWorkCenter: number | null
  duration: number | string
  workOrder: string
  inspectionCheckpoints: number[]
}

interface WorkflowForm {
  id: number | null
  name: string
  nameAr: string
  description: string
  descriptionAr: string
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
const checkpointDraft = ref({
  name: '',
  nameAr: '',
  criteria: '',
  criteriaAr: '',
  tools: '',
  toolsAr: '',
})

const emptyForm = (): WorkflowForm => ({
  id: null,
  name: '',
  nameAr: '',
  description: '',
  descriptionAr: '',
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
      (workflow.name_ar ?? '').toLowerCase().includes(query) ||
      (workflow.description ?? '').toLowerCase().includes(query) ||
      (workflow.description_ar ?? '').toLowerCase().includes(query)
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
  return product ? pickLocalized(product.name, product.name_ar) : '—'
}

const workCenterName = (workCenterId: number | null | undefined) => {
  if (workCenterId === null || workCenterId === undefined) return t('workflows.unassigned')
  const workCenter = workCenters.value.find((item) => item.id === Number(workCenterId))
  return workCenter ? pickLocalized(workCenter.name, workCenter.name_ar) : '—'
}

const checkpointName = (checkpointId: number) => {
  const checkpoint = checkpoints.value.find((item) => item.id === Number(checkpointId))
  return checkpoint
    ? pickLocalized(checkpoint.checkpoint_name, checkpoint.checkpoint_name_ar)
    : t('workflows.unknownCheckpoint', { id: checkpointId })
}

const stageCount = (workflow: WorkflowRow) => workflow.stages?.length ?? 0

const stageMinutes = (stages: StageRow[] | StageDraft[]) =>
  stages.reduce((total, stage) => total + (Number(stage.duration) || 0), 0)

const formatMinutes = (minutes: number) => {
  if (minutes <= 0) return t('workflows.duration.zero')
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours === 0) return t('workflows.duration.minutes', { count: rest })
  if (rest === 0) return t('workflows.duration.hours', { count: hours })
  return t('workflows.duration.hoursMinutes', { hours, minutes: rest })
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
    listError.value = t('workflows.loadFailed')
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
    toast.error(t('workflows.loadOneFailed'), t('workflows.retryHint'))
    return null
  }
}

const toForm = (workflow: WorkflowRow): WorkflowForm => ({
  id: workflow.id,
  name: workflow.name,
  nameAr: workflow.name_ar ?? '',
  description: workflow.description ?? '',
  descriptionAr: workflow.description_ar ?? '',
  productId: workflow.product ?? null,
  stages: (workflow.stages ?? []).map((stage) => ({
    name: stage.name,
    nameAr: stage.name_ar ?? '',
    description: stage.description ?? '',
    descriptionAr: stage.description_ar ?? '',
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
    nameAr: '',
    description: '',
    descriptionAr: '',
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
  checkpointDraft.value = {
    name: '',
    nameAr: '',
    criteria: '',
    criteriaAr: '',
    tools: '',
    toolsAr: '',
  }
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
    checkpointErrors.value.checkpoint_name = t('workflows.errors.checkpointNameRequired')
  }
  if (!checkpointDraft.value.criteria.trim()) {
    checkpointErrors.value.inspection_criteria = t('workflows.errors.criteriaRequired')
  }
  if (!checkpointDraft.value.tools.trim()) {
    checkpointErrors.value.tools_equipment_required = t('workflows.errors.toolsRequired')
  }
  return Object.keys(checkpointErrors.value).length === 0
}

const saveCheckpoint = async () => {
  if (checkpointSaving.value || !validateCheckpoint()) return

  checkpointSaving.value = true
  try {
    const { data } = await axios.post(CHECKPOINTS_URL, {
      checkpoint_name: checkpointDraft.value.name.trim(),
      checkpoint_name_ar: checkpointDraft.value.nameAr.trim(),
      inspection_criteria: checkpointDraft.value.criteria.trim(),
      inspection_criteria_ar: checkpointDraft.value.criteriaAr.trim(),
      tools_equipment_required: checkpointDraft.value.tools.trim(),
      tools_equipment_required_ar: checkpointDraft.value.toolsAr.trim(),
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

    toast.success(
      t('workflows.checkpointCreated'),
      pickLocalized(created.checkpoint_name, created.checkpoint_name_ar),
    )
    closeCheckpointDialog()
  } catch (error: any) {
    console.error('Error saving inspection checkpoint:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
        checkpointErrors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
    }
    toast.error(t('workflows.checkpointFailed'), t('validation.fixErrors'))
  } finally {
    checkpointSaving.value = false
  }
}

const validate = () => {
  errors.value = {}
  stageErrors.value = {}
  let isValid = true

  if (!form.value.name.trim()) {
    errors.value.name = t('workflows.errors.nameRequired')
    isValid = false
  }

  if (form.value.productId === null) {
    errors.value.product = t('workflows.errors.selectProduct')
    isValid = false
  }

  if (!form.value.description.trim()) {
    errors.value.description = t('workflows.errors.descriptionRequired')
    isValid = false
  }

  if (form.value.stages.length === 0) {
    errors.value.stages = t('workflows.errors.stagesRequired')
    isValid = false
  }

  form.value.stages.forEach((stage, index) => {
    if (!stage.name.trim()) {
      stageErrors.value[`${index}-name`] = t('workflows.errors.stageNameRequired')
      isValid = false
    }
    if (!stage.description.trim()) {
      stageErrors.value[`${index}-description`] = t('workflows.errors.stageDescriptionRequired')
      isValid = false
    }
    const duration = Number(stage.duration)
    if (!Number.isFinite(duration) || duration < 1) {
      stageErrors.value[`${index}-duration`] = t('workflows.errors.minDuration')
      isValid = false
    } else if (!Number.isInteger(duration)) {
      stageErrors.value[`${index}-duration`] = t('workflows.errors.wholeMinutes')
      isValid = false
    }
  })

  if (!isValid) {
    toast.error(t('workflows.errors.checkFields'), t('workflows.errors.missingDetails'))
  }

  return isValid
}

const saveWorkflow = async () => {
  if (saving.value || !validate()) return

  const payload = {
    name: form.value.name.trim(),
    name_ar: form.value.nameAr.trim(),
    description: form.value.description.trim(),
    description_ar: form.value.descriptionAr.trim(),
    product_id: form.value.productId,
    assigned_work_center: form.value.stages[0]?.assignedWorkCenter ?? null,
    stages: form.value.stages.map((stage) => ({
      name: stage.name.trim(),
      name_ar: stage.nameAr.trim(),
      description: stage.description.trim(),
      description_ar: stage.descriptionAr.trim(),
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
      toast.success(t('workflows.updated'), pickLocalized(payload.name, payload.name_ar))
    } else {
      const { data } = await axios.post(WORKFLOWS_URL, payload)
      workflows.value.push(data as WorkflowRow)
      toast.success(t('workflows.created'), pickLocalized(payload.name, payload.name_ar))
    }
    closeForm()
  } catch (error: any) {
    console.error('Error saving workflow:', error)
    applyApiErrors(error?.response?.data)
    toast.error(t('workflows.saveFailed'), t('validation.fixErrors'))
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
    title: t('workflows.deleteTitle'),
    message: t('workflows.deleteMessage', {
      name: pickLocalized(workflow.name, workflow.name_ar),
    }),
    confirmLabel: t('workflows.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = workflows.value.findIndex((row) => row.id === workflow.id)
  if (index === -1) return

  const removed = workflows.value[index]
  workflows.value.splice(index, 1)

  try {
    await axios.delete(`${WORKFLOWS_URL}${workflow.id}/`)
    toast.success(t('workflows.deleted'), pickLocalized(workflow.name, workflow.name_ar))
  } catch (error) {
    console.error(`Error deleting workflow ${workflow.id}:`, error)
    if (removed) workflows.value.splice(index, 0, removed)
    toast.error(t('workflows.deleteFailed'), t('workflows.deleteRestored'))
  }
}

onMounted(() => {
  fetchWorkflows()
  fetchProducts()
  fetchWorkCenters()
  fetchCheckpoints()
})
</script>
