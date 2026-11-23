<template>
  <Popup
    :embedded="embedded"
    :visible="showReportedIssuesPopup"
    @update:visible="(value: boolean) => emitEvent('update:showReportedIssuesPopup', value)"
  >
    <Tabs :items="tabs" :model-value="activeTab" @update:model-value="setTab" />

    <!-- ============================ Issues ============================ -->
    <section v-if="activeTab === 'issues'" class="mt-4">
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="issue-search" class="sr-only">{{ t('reportedIssues.issues.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="issue-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('reportedIssues.issues.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-40">
            <label for="issue-status-filter" class="sr-only">
              {{ t('reportedIssues.issues.filterStatus') }}
            </label>
            <select id="issue-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="all">{{ t('reportedIssues.issues.allStatuses') }}</option>
              <option value="Active">{{ enumLabel('issueStatus', 'Active') }}</option>
              <option value="Resolved">{{ enumLabel('issueStatus', 'Resolved') }}</option>
            </select>
          </div>
        </div>

        <Button class="w-full shrink-0 sm:w-auto" @click="openNewIssue">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('reportedIssues.issues.newIssue') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="issuesLoading">{{ t('reportedIssues.issues.loading') }}</template>
          <template v-else>
            {{
              t(
                'reportedIssues.issues.showing',
                { shown: filteredIssues.length, total: issues.length },
                issues.length,
              )
            }}
          </template>
        </p>

        <Button v-if="hasIssueFilters" variant="ghost" size="sm" @click="clearIssueFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('reportedIssues.clearFilters') }}
        </Button>
      </div>

      <div
        v-if="issuesError"
        role="alert"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ issuesError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchIssues">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <div v-else class="mt-3">
        <!-- Desktop table -->
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.issues.columns.issue') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.issues.columns.category') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.issues.columns.affectedItem') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.issues.columns.priority') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  {{ t('reportedIssues.issues.columns.reported') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.issues.columns.status') }}
                </th>
                <th scope="col" class="px-2 py-2.5 text-end font-semibold xl:px-3">
                  {{ t('reportedIssues.issues.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <SkeletonRows v-if="issuesLoading" :rows="4" :cols="7" />
              <tr v-else-if="filteredIssues.length === 0">
                <td colspan="7">
                  <EmptyState
                    :icon="CircleAlert"
                    :title="
                      hasIssueFilters
                        ? t('reportedIssues.issues.emptyMatchTitle')
                        : t('reportedIssues.issues.emptyTitle')
                    "
                    :description="
                      hasIssueFilters
                        ? t('reportedIssues.issues.emptyMatchHint')
                        : t('reportedIssues.issues.emptyHint')
                    "
                  >
                    <Button
                      v-if="hasIssueFilters"
                      variant="secondary"
                      size="sm"
                      @click="clearIssueFilters"
                    >
                      {{ t('reportedIssues.clearFilters') }}
                    </Button>
                    <Button v-else size="sm" @click="openNewIssue">
                      {{ t('reportedIssues.issues.newIssue') }}
                    </Button>
                  </EmptyState>
                </td>
              </tr>
              <template v-else>
                <tr
                  v-for="issue in filteredIssues"
                  :key="issue.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg tabular-nums">#{{ issue.id }}</p>
                    <p
                      v-if="issue.description || issue.description_ar"
                      class="mt-0.5 line-clamp-1 max-w-[20rem] text-xs text-fg-subtle"
                    >
                      <LocalizedText
                        :en="issue.description"
                        :ar="issue.description_ar"
                        :show-missing="false"
                      />
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">
                      {{ formatDate(issue.created_at) }}
                    </p>
                  </td>
                  <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                    {{ categoryLabel(issue) }}
                  </td>
                  <td class="max-w-[14rem] px-3 py-3">
                    <p class="truncate text-fg-muted">
                      {{ pickLocalized(issue.affected_item, issue.affected_item_ar) }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="priorityTone(issue.priority)" dot>
                      {{ enumLabel('priority', issue.priority) }}
                    </Badge>
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                    {{ formatDate(issue.created_at) }}
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="issueStatus(issue) === 'Active' ? 'success' : 'neutral'" dot>
                      {{ enumLabel('issueStatus', issueStatus(issue)) }}
                    </Badge>
                  </td>
                  <td class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="t('reportedIssues.issues.editIssue')"
                        size="sm"
                        :disabled="editingId === issue.id"
                        @click="openEditIssue(issue)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="t('reportedIssues.issues.deleteIssue')"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="deleteIssue(issue)"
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
        <div class="md:hidden">
          <div v-if="issuesLoading" class="grid gap-3" aria-hidden="true">
            <div
              v-for="n in 3"
              :key="n"
              class="animate-pulse rounded-card border border-line bg-surface p-4"
            >
              <div class="h-4 w-1/3 rounded bg-surface-muted" />
              <div class="mt-2 h-3 w-2/3 rounded bg-surface-muted" />
              <div class="mt-4 h-3 w-1/2 rounded bg-surface-muted" />
            </div>
          </div>

          <EmptyState
            v-else-if="filteredIssues.length === 0"
            :icon="CircleAlert"
            :title="
              hasIssueFilters
                ? t('reportedIssues.issues.emptyMatchTitle')
                : t('reportedIssues.issues.emptyTitle')
            "
            :description="
              hasIssueFilters
                ? t('reportedIssues.issues.emptyMatchHint')
                : t('reportedIssues.issues.emptyHint')
            "
          >
            <Button v-if="hasIssueFilters" variant="secondary" size="sm" @click="clearIssueFilters">
              {{ t('reportedIssues.clearFilters') }}
            </Button>
            <Button v-else size="sm" @click="openNewIssue">
              {{ t('reportedIssues.issues.newIssue') }}
            </Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="issue in filteredIssues"
              :key="issue.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-fg tabular-nums">
                    {{ t('reportedIssues.issues.issueNumber', { id: issue.id }) }}
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">{{ categoryLabel(issue) }}</p>
                </div>
                <Badge :tone="priorityTone(issue.priority)" dot>
                  {{ enumLabel('priority', issue.priority) }}
                </Badge>
              </div>

              <p class="mt-2 text-sm text-fg">
                {{ pickLocalized(issue.affected_item, issue.affected_item_ar) }}
              </p>
              <p
                v-if="issue.description || issue.description_ar"
                class="mt-1 line-clamp-2 text-xs text-fg-muted"
              >
                <LocalizedText
                  :en="issue.description"
                  :ar="issue.description_ar"
                  :show-missing="false"
                />
              </p>

              <div class="mt-3 flex items-center justify-between gap-2">
                <p class="text-xs text-fg-subtle">{{ formatDate(issue.created_at) }}</p>
                <Badge :tone="issueStatus(issue) === 'Active' ? 'success' : 'neutral'" dot>
                  {{ enumLabel('issueStatus', issueStatus(issue)) }}
                </Badge>
              </div>

              <div class="mt-3 grid grid-cols-2 gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  :loading="editingId === issue.id"
                  @click="openEditIssue(issue)"
                >
                  {{ t('reportedIssues.edit') }}
                </Button>
                <Button variant="danger" size="sm" @click="deleteIssue(issue)">
                  {{ t('reportedIssues.delete') }}
                </Button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <!-- ==================== Production performance ==================== -->
    <section v-else-if="activeTab === 'production'" class="mt-4">
      <div v-if="productionLoading" class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div
          v-for="n in 4"
          :key="n"
          class="h-24 animate-pulse rounded-card border border-line bg-surface"
        />
      </div>

      <div
        v-else-if="productionError"
        role="alert"
        class="flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ productionError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchProduction">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <template v-else-if="productionData.length">
        <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            :label="t('reportedIssues.production.orders')"
            :value="productionTotals.orders"
            :hint="t('reportedIssues.production.ordersHint')"
            :icon="Factory"
          />
          <StatCard
            :label="t('reportedIssues.production.completed')"
            :value="productionTotals.completed"
            :hint="t('reportedIssues.production.completedHint')"
            tone="success"
            :icon="CheckCircle2"
          />
          <StatCard
            :label="t('reportedIssues.production.completionRate')"
            :value="`${productionTotals.rate}%`"
            :hint="t('reportedIssues.production.completionRateHint')"
            tone="accent"
            :icon="ChartColumn"
          />
          <StatCard
            :label="t('reportedIssues.production.delayed')"
            :value="productionTotals.delayed"
            :hint="t('reportedIssues.production.delayedHint')"
            :tone="productionTotals.delayed ? 'danger' : 'neutral'"
            :icon="Clock"
          />
        </div>

        <div class="mt-4 hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.production.columns.line') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.production.columns.orders') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.production.columns.completed') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.production.columns.completion') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 text-end font-semibold xl:table-cell">
                  {{ t('reportedIssues.production.columns.avgDuration') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.production.columns.delayed') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr
                v-for="row in productionData"
                :key="row.production_line"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3 font-medium text-fg">
                  {{ pickLocalized(row.production_line, row.production_line_ar) }}
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ row.total_orders }}
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ row.completed_orders }}
                </td>
                <td class="px-3 py-3">
                  <div class="flex items-center gap-2">
                    <div class="h-1.5 w-24 overflow-hidden rounded-full bg-surface-muted">
                      <div
                        class="h-full rounded-full bg-accent"
                        :style="{ width: `${completionRate(row)}%` }"
                      />
                    </div>
                    <span class="text-xs font-medium text-fg-muted tabular-nums">
                      {{ completionRate(row) }}%
                    </span>
                  </div>
                </td>
                <td
                  class="hidden px-3 py-3 text-end whitespace-nowrap text-fg-muted xl:table-cell"
                >
                  {{ formatDjangoDuration(row.average_duration) }}
                </td>
                <td class="px-3 py-3 text-end tabular-nums">
                  <Badge v-if="row.delayed_orders" tone="danger">{{ row.delayed_orders }}</Badge>
                  <span v-else class="text-fg-subtle">0</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="mt-3 grid gap-3 md:hidden">
          <li
            v-for="row in productionData"
            :key="row.production_line"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <p class="text-sm font-semibold text-fg">
                {{ pickLocalized(row.production_line, row.production_line_ar) }}
              </p>
              <Badge v-if="row.delayed_orders" tone="danger">
                {{ t('reportedIssues.production.delayedCount', { count: row.delayed_orders }) }}
              </Badge>
              <Badge v-else tone="success">{{ t('reportedIssues.production.onSchedule') }}</Badge>
            </div>

            <div class="mt-3">
              <div class="flex items-center justify-between text-xs text-fg-subtle">
                <span>{{ t('reportedIssues.production.completion') }}</span>
                <span class="font-medium text-fg tabular-nums">{{ completionRate(row) }}%</span>
              </div>
              <div class="mt-1 h-1.5 overflow-hidden rounded-full bg-surface-muted">
                <div
                  class="h-full rounded-full bg-accent"
                  :style="{ width: `${completionRate(row)}%` }"
                />
              </div>
            </div>

            <dl class="mt-3 grid grid-cols-3 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('reportedIssues.production.columns.orders') }}</dt>
                <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ row.total_orders }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">
                  {{ t('reportedIssues.production.columns.completed') }}
                </dt>
                <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ row.completed_orders }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">
                  {{ t('reportedIssues.production.columns.avgDuration') }}
                </dt>
                <dd class="mt-0.5 font-medium text-fg">
                  {{ formatDjangoDuration(row.average_duration) }}
                </dd>
              </div>
            </dl>
          </li>
        </ul>
      </template>

      <EmptyState
        v-else
        :icon="ChartColumn"
        :title="t('reportedIssues.production.emptyTitle')"
        :description="t('reportedIssues.production.emptyHint')"
      />
    </section>

    <!-- ====================== Workflow analysis ====================== -->
    <section v-else-if="activeTab === 'workflow'" class="mt-4">
      <div
        v-if="workflowError"
        role="alert"
        class="mb-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ workflowError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchWorkflow">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <div class="hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.workflow.columns.workflow') }}
                </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.workflow.columns.stages') }}
                </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.workflow.columns.avgStage') }}
                </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.workflow.columns.inspections') }}
                </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                {{ t('reportedIssues.workflow.columns.longestStage') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="workflowLoading" :rows="3" :cols="5" />
            <tr v-else-if="workflowData.length === 0">
              <td colspan="5">
                <EmptyState
                  :icon="Workflow"
                  :title="t('reportedIssues.workflow.emptyTitle')"
                  :description="t('reportedIssues.workflow.emptyHint')"
                />
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="row in workflowData"
                :key="row.workflow.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3 font-medium text-fg">
                  <LocalizedText :en="row.workflow.name" :ar="row.workflow.name_ar" />
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ row.total_stages }}
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ formatMinutes(row.avg_stage_duration) }}
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ row.total_inspection_points }}
                </td>
                <td class="hidden px-3 py-3 text-fg-muted lg:table-cell">
                  <template v-if="row.longest_stage">
                    <LocalizedText
                      :en="row.longest_stage.name"
                      :ar="row.longest_stage.name_ar"
                      :show-missing="false"
                    />
                    <span class="text-fg-subtle">
                      ({{ formatMinutes(row.longest_stage.duration) }})
                    </span>
                  </template>
                  <span v-else class="text-fg-subtle">—</span>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <div class="md:hidden">
        <div v-if="workflowLoading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 2"
            :key="n"
            class="h-28 animate-pulse rounded-card border border-line bg-surface"
          />
        </div>

        <EmptyState
          v-else-if="workflowData.length === 0"
          :icon="Workflow"
          :title="t('reportedIssues.workflow.emptyTitle')"
          :description="t('reportedIssues.workflow.emptyHint')"
        />

        <ul v-else class="grid gap-3">
          <li
            v-for="row in workflowData"
            :key="row.workflow.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <p class="text-sm font-semibold text-fg">
              <LocalizedText :en="row.workflow.name" :ar="row.workflow.name_ar" />
            </p>

            <dl class="mt-3 grid grid-cols-3 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('reportedIssues.workflow.columns.stages') }}</dt>
                <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ row.total_stages }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('reportedIssues.workflow.columns.avgStage') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">
                  {{ formatMinutes(row.avg_stage_duration) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">
                  {{ t('reportedIssues.workflow.columns.inspections') }}
                </dt>
                <dd class="mt-0.5 font-medium text-fg tabular-nums">
                  {{ row.total_inspection_points }}
                </dd>
              </div>
            </dl>

            <p class="mt-3 text-xs text-fg-subtle">
              {{ t('reportedIssues.workflow.longestStageLabel') }}
              <span class="font-medium text-fg">
                <template v-if="row.longest_stage">
                  <LocalizedText
                    :en="row.longest_stage.name"
                    :ar="row.longest_stage.name_ar"
                    :show-missing="false"
                  />
                  ({{ formatMinutes(row.longest_stage.duration) }})
                </template>
                <template v-else>—</template>
              </span>
            </p>
          </li>
        </ul>
      </div>
    </section>

    <!-- ========================= Order status ========================= -->
    <section v-else-if="activeTab === 'orders'" class="mt-4">
      <div
        v-if="orderError"
        role="alert"
        class="mb-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ orderError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchOrders">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <p v-if="!orderLoading && !orderError && orderData.length" class="mb-3 text-xs text-fg-subtle">
        {{
          t('reportedIssues.orders.summary', {
            statuses: orderTotals.statuses,
            orders: orderTotals.orders,
            quantity: orderTotals.quantity,
          })
        }}
      </p>

      <div class="hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">
                {{ t('reportedIssues.orders.columns.status') }}
              </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                {{ t('reportedIssues.orders.columns.orders') }}
              </th>
              <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                {{ t('reportedIssues.orders.columns.totalQuantity') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="orderLoading" :rows="3" :cols="3" />
            <tr v-else-if="orderData.length === 0">
              <td colspan="3">
                <EmptyState
                  :icon="Boxes"
                  :title="t('reportedIssues.orders.emptyTitle')"
                  :description="t('reportedIssues.orders.emptyHint')"
                />
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="row in orderData"
                :key="row.status"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3">
                  <Badge :tone="orderStatusTone(row.status)" dot>
                    {{ enumLabel('productionOrderStatus', row.status) }}
                  </Badge>
                </td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">{{ row.count }}</td>
                <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                  {{ row.total_quantity }}
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <div class="md:hidden">
        <div v-if="orderLoading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 2"
            :key="n"
            class="h-20 animate-pulse rounded-card border border-line bg-surface"
          />
        </div>

        <EmptyState
          v-else-if="orderData.length === 0"
          :icon="Boxes"
          :title="t('reportedIssues.orders.emptyTitle')"
          :description="t('reportedIssues.orders.emptyHint')"
        />

        <ul v-else class="grid gap-3">
          <li
            v-for="row in orderData"
            :key="row.status"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-center justify-between gap-3">
              <Badge :tone="orderStatusTone(row.status)" dot>
                {{ enumLabel('productionOrderStatus', row.status) }}
              </Badge>
              <p class="text-sm font-semibold text-fg tabular-nums">
                {{ t('reportedIssues.orders.ordersCount', { count: row.count }) }}
              </p>
            </div>
            <p class="mt-2 text-xs text-fg-subtle">
              {{ t('reportedIssues.orders.totalQuantity') }}
              <span class="font-medium text-fg tabular-nums">{{ row.total_quantity }}</span>
            </p>
          </li>
        </ul>
      </div>
    </section>

    <!-- ========================= Stage durations ========================= -->
    <section v-else-if="activeTab === 'stages'" class="mt-4">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="relative w-full sm:max-w-sm">
          <label for="stage-search" class="sr-only">{{ t('reportedIssues.stages.filterLabel') }}</label>
          <Search
            class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="stage-search"
            v-model="workflowFilter"
            type="search"
            :placeholder="t('reportedIssues.stages.filterPlaceholder')"
            :class="searchControlClasses"
          />
        </div>

        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="stageLoading">{{ t('reportedIssues.stages.loading') }}</template>
          <template v-else>
            {{
              t('reportedIssues.stages.showing', {
                shown: filteredStageData.length,
                total: stageData.length,
              })
            }}
          </template>
        </p>
      </div>

      <div
        v-if="stageError"
        role="alert"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ stageError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchStages">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <div v-else class="mt-3">
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.workflow.columns.workflow') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.stages.columns.stage') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.stages.columns.average') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.stages.columns.fastest') }}
                </th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('reportedIssues.stages.columns.slowest') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <SkeletonRows v-if="stageLoading" :rows="4" :cols="5" />
              <tr v-else-if="filteredStageData.length === 0">
                <td colspan="5">
                  <EmptyState
                    :icon="Clock"
                    :title="
                      workflowFilter
                        ? t('reportedIssues.stages.emptyMatchTitle')
                        : t('reportedIssues.stages.emptyTitle')
                    "
                    :description="
                      workflowFilter
                        ? t('reportedIssues.stages.emptyMatchHint')
                        : t('reportedIssues.stages.emptyHint')
                    "
                  >
                    <Button
                      v-if="workflowFilter"
                      variant="secondary"
                      size="sm"
                      @click="workflowFilter = ''"
                    >
                      {{ t('reportedIssues.clearFilter') }}
                    </Button>
                  </EmptyState>
                </td>
              </tr>
              <template v-else>
                <tr
                  v-for="row in filteredStageData"
                  :key="row.workflow_name + row.stage_name"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3 font-medium text-fg">
                    <LocalizedText :en="row.workflow_name" :ar="row.workflow_name_ar" />
                  </td>
                  <td class="px-3 py-3 text-fg-muted">
                    <LocalizedText :en="row.stage_name" :ar="row.stage_name_ar" />
                  </td>
                  <td class="px-3 py-3 text-end">
                    <span class="font-medium text-fg">{{
                      formatMinutes(row.avg_duration_minutes)
                    }}</span>
                    <span class="block text-xs text-fg-subtle tabular-nums">
                      {{ secondsLabel(row.avg_duration_seconds) }}
                    </span>
                  </td>
                  <td class="px-3 py-3 text-end">
                    <span class="font-medium text-fg">{{
                      formatMinutes(row.min_duration_minutes)
                    }}</span>
                    <span class="block text-xs text-fg-subtle tabular-nums">
                      {{ secondsLabel(row.min_duration_seconds) }}
                    </span>
                  </td>
                  <td class="px-3 py-3 text-end">
                    <span class="font-medium text-fg">{{
                      formatMinutes(row.max_duration_minutes)
                    }}</span>
                    <span class="block text-xs text-fg-subtle tabular-nums">
                      {{ secondsLabel(row.max_duration_seconds) }}
                    </span>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <div class="md:hidden">
          <div v-if="stageLoading" class="grid gap-3" aria-hidden="true">
            <div
              v-for="n in 3"
              :key="n"
              class="h-28 animate-pulse rounded-card border border-line bg-surface"
            />
          </div>

          <EmptyState
            v-else-if="filteredStageData.length === 0"
            :icon="Clock"
            :title="
              workflowFilter
                ? t('reportedIssues.stages.emptyMatchTitle')
                : t('reportedIssues.stages.emptyTitle')
            "
            :description="
              workflowFilter
                ? t('reportedIssues.stages.emptyMatchHint')
                : t('reportedIssues.stages.emptyHint')
            "
          >
            <Button
              v-if="workflowFilter"
              variant="secondary"
              size="sm"
              @click="workflowFilter = ''"
            >
              {{ t('reportedIssues.clearFilter') }}
            </Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="row in filteredStageData"
              :key="row.workflow_name + row.stage_name"
              class="rounded-card border border-line bg-surface p-4"
            >
              <p class="text-sm font-semibold text-fg">
                <LocalizedText :en="row.stage_name" :ar="row.stage_name_ar" />
              </p>
              <p class="mt-0.5 text-xs text-fg-subtle">
                <LocalizedText :en="row.workflow_name" :ar="row.workflow_name_ar" />
              </p>

              <dl class="mt-3 grid grid-cols-3 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">{{ t('reportedIssues.stages.average') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">
                    {{ formatMinutes(row.avg_duration_minutes) }}
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('reportedIssues.stages.fastest') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">
                    {{ formatMinutes(row.min_duration_minutes) }}
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('reportedIssues.stages.slowest') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">
                    {{ formatMinutes(row.max_duration_minutes) }}
                  </dd>
                </div>
              </dl>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <!-- ======================== Scheduled reports ======================== -->
    <section v-else-if="activeTab === 'scheduled'" class="mt-4">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="scheduledLoading">
            {{ t('reportedIssues.scheduled.loading') }}
          </template>
          <template v-else>
            {{
              t(
                'reportedIssues.scheduled.showing',
                { count: scheduledData.length },
                scheduledData.length,
              )
            }}
          </template>
        </p>

        <Button class="w-full shrink-0 sm:w-auto" @click="openNewSchedule">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('reportedIssues.scheduled.newSchedule') }}
        </Button>
      </div>

      <div
        v-if="scheduledError"
        role="alert"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ scheduledError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchScheduled">
          {{ t('reportedIssues.retry') }}
        </Button>
      </div>

      <div v-else class="mt-3">
        <div class="hidden overflow-x-auto rounded-card border border-line md:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.scheduled.columns.report') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.scheduled.columns.frequency') }}
                </th>
                <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                  {{ t('reportedIssues.scheduled.columns.recipients') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.scheduled.columns.nextRun') }}
                </th>
                <th scope="col" class="px-3 py-2.5 font-semibold">
                  {{ t('reportedIssues.scheduled.columns.status') }}
                </th>
                <th scope="col" class="px-2 py-2.5 text-end font-semibold xl:px-3">
                  {{ t('reportedIssues.scheduled.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <SkeletonRows v-if="scheduledLoading" :rows="3" :cols="6" />
              <tr v-else-if="scheduledData.length === 0">
                <td colspan="6">
                  <EmptyState
                    :icon="CalendarClock"
                    :title="t('reportedIssues.scheduled.emptyTitle')"
                    :description="t('reportedIssues.scheduled.emptyHint')"
                  >
                    <Button size="sm" @click="openNewSchedule">
                      {{ t('reportedIssues.scheduled.newSchedule') }}
                    </Button>
                  </EmptyState>
                </td>
              </tr>
              <template v-else>
                <tr
                  v-for="report in scheduledData"
                  :key="report.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">
                      {{ reportTypeLabel(report.report_type) }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">{{ report.recipients }}</p>
                  </td>
                  <td class="px-3 py-3 text-fg-muted">{{ frequencyLabel(report.frequency) }}</td>
                  <td class="hidden max-w-[18rem] px-3 py-3 text-fg-muted xl:table-cell">
                    <p class="truncate">{{ report.recipients || '—' }}</p>
                  </td>
                  <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                    {{ formatDateTime(report.next_run) }}
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="report.is_active ? 'success' : 'neutral'" dot>
                      {{
                        report.is_active
                          ? t('reportedIssues.active')
                          : t('reportedIssues.inactive')
                      }}
                    </Badge>
                  </td>
                  <td class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton :label="t('reportedIssues.scheduled.editSchedule')" size="sm" @click="openEditSchedule(report)">
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="t('reportedIssues.scheduled.deleteSchedule')"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="deleteSchedule(report)"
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

        <div class="md:hidden">
          <div v-if="scheduledLoading" class="grid gap-3" aria-hidden="true">
            <div
              v-for="n in 2"
              :key="n"
              class="h-28 animate-pulse rounded-card border border-line bg-surface"
            />
          </div>

          <EmptyState
            v-else-if="scheduledData.length === 0"
            :icon="CalendarClock"
            :title="t('reportedIssues.scheduled.emptyTitle')"
            :description="t('reportedIssues.scheduled.emptyHint')"
          >
            <Button size="sm" @click="openNewSchedule">
              {{ t('reportedIssues.scheduled.newSchedule') }}
            </Button>
          </EmptyState>

          <ul v-else class="grid gap-3">
            <li
              v-for="report in scheduledData"
              :key="report.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-fg">
                    {{ reportTypeLabel(report.report_type) }}
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{ frequencyLabel(report.frequency) }}
                  </p>
                </div>
                <Badge :tone="report.is_active ? 'success' : 'neutral'" dot>
                  {{
                    report.is_active ? t('reportedIssues.active') : t('reportedIssues.inactive')
                  }}
                </Badge>
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div class="min-w-0">
                  <dt class="text-fg-subtle">
                    {{ t('reportedIssues.scheduled.recipients') }}
                  </dt>
                  <dd class="mt-0.5 truncate font-medium text-fg">
                    {{ report.recipients || '—' }}
                  </dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('reportedIssues.scheduled.nextRun') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg">{{ formatDateTime(report.next_run) }}</dd>
                </div>
              </dl>

              <div class="mt-3 grid grid-cols-2 gap-2">
                <Button variant="secondary" size="sm" @click="openEditSchedule(report)">
                  {{ t('reportedIssues.edit') }}
                </Button>
                <Button variant="danger" size="sm" @click="deleteSchedule(report)">
                  {{ t('reportedIssues.delete') }}
                </Button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <!-- Issue dialog -->
    <Popup
      :title="
        issueDialogId
          ? t('reportedIssues.issueDialog.editTitle')
          : t('reportedIssues.issueDialog.createTitle')
      "
      size="md"
      :visible="showIssueDialog"
      @update:visible="closeIssueDialog"
    >
      <form id="issue-form" class="space-y-4" novalidate @submit.prevent="submitIssue">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('reportedIssues.issueDialog.fields.category')"
            html-for="issue-category"
            required
            :error="issueErrors.category"
          >
            <select
              id="issue-category"
              v-model="issueForm.category"
              :class="controlClasses"
              :aria-invalid="issueErrors.category ? true : undefined"
              @change="clearIssueError('category')"
            >
              <option value="">{{ t('reportedIssues.issueDialog.placeholders.selectCategory') }}</option>
              <option value="Equipment">{{ enumLabel('issueCategory', 'Equipment') }}</option>
              <option value="Production">{{ enumLabel('issueCategory', 'Production') }}</option>
              <option value="Quality">{{ enumLabel('issueCategory', 'Quality') }}</option>
              <option value="Maintenance">{{ enumLabel('issueCategory', 'Maintenance') }}</option>
            </select>
          </Field>

          <Field
            :label="t('reportedIssues.issueDialog.fields.categoryAr')"
            html-for="issue-category-ar"
            :error="issueErrors.category_ar"
          >
            <input
              id="issue-category-ar"
              v-model="issueForm.categoryAr"
              type="text"
              maxlength="255"
              dir="rtl"
              :class="controlClasses"
              @input="clearIssueError('category_ar')"
            />
          </Field>
        </div>

        <BilingualField
          id="issue-item"
          v-model="issueForm.affected_item"
          :ar="issueForm.affectedItemAr"
          :label="t('reportedIssues.issueDialog.fields.affectedItem')"
          required
          :placeholder="t('reportedIssues.issueDialog.placeholders.affectedItem')"
          :error="issueErrors.affected_item"
          @update:ar="issueForm.affectedItemAr = $event"
        />

        <Field :label="t('reportedIssues.issueDialog.fields.priority')" required :error="issueErrors.priority">
          <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <label
              v-for="priority in priorities"
              :key="priority.value"
              class="flex cursor-pointer items-center justify-center gap-2 rounded-control border px-3 py-2.5 text-sm font-medium transition-colors"
              :class="
                issueForm.priority === priority.value
                  ? 'border-accent bg-accent-soft text-accent'
                  : 'border-line bg-surface text-fg-muted hover:bg-surface-muted hover:text-fg'
              "
            >
              <input
                v-model="issueForm.priority"
                type="radio"
                name="issue-priority"
                :value="priority.value"
                class="sr-only"
                @change="clearIssueError('priority')"
              />
              <span
                class="size-2 rounded-full"
                :class="priorityDot[priority.value]"
                aria-hidden="true"
              />
              {{ enumLabel('priority', priority.value) }}
            </label>
          </div>
        </Field>

        <TranslationTabs
          id="issue-description"
          v-model="issueForm.description"
          :ar="issueForm.descriptionAr"
          :label="t('reportedIssues.issueDialog.fields.description')"
          :placeholder="t('reportedIssues.issueDialog.placeholders.description')"
          :error="issueErrors.description"
          :rows="4"
          @update:ar="issueForm.descriptionAr = $event"
        />
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="issueSaving" @click="closeIssueDialog">
            {{ t('reportedIssues.cancel') }}
          </Button>
          <Button type="submit" form="issue-form" :loading="issueSaving">
            {{
              issueDialogId
                ? t('reportedIssues.saveChanges')
                : t('reportedIssues.issueDialog.submit')
            }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Schedule dialog -->
    <Popup
      :title="
        scheduleDialogId
          ? t('reportedIssues.scheduleDialog.editTitle')
          : t('reportedIssues.scheduleDialog.createTitle')
      "
      size="md"
      :visible="showScheduleDialog"
      @update:visible="closeScheduleDialog"
    >
      <form id="schedule-form" class="space-y-4" novalidate @submit.prevent="submitSchedule">
        <Field
          :label="t('reportedIssues.scheduleDialog.fields.report')"
          html-for="schedule-type"
          required
          :error="scheduleErrors.report_type"
        >
          <select
            id="schedule-type"
            v-model="scheduleForm.report_type"
            :class="controlClasses"
            :aria-invalid="scheduleErrors.report_type ? true : undefined"
            @change="clearScheduleError('report_type')"
          >
            <option value="production_performance">
              {{ enumLabel('reportType', 'production_performance') }}
            </option>
            <option value="workflow_analysis">
              {{ enumLabel('reportType', 'workflow_analysis') }}
            </option>
            <option value="order_status">
              {{ enumLabel('reportType', 'order_status') }}
            </option>
            <option value="stage_durations">
              {{ enumLabel('reportType', 'stage_durations') }}
            </option>
          </select>
        </Field>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('reportedIssues.scheduleDialog.fields.frequency')"
            html-for="schedule-frequency"
            required
            :error="scheduleErrors.frequency"
          >
            <select
              id="schedule-frequency"
              v-model="scheduleForm.frequency"
              :class="controlClasses"
              :aria-invalid="scheduleErrors.frequency ? true : undefined"
              @change="clearScheduleError('frequency')"
            >
              <option value="daily">{{ enumLabel('reportFrequency', 'daily') }}</option>
              <option value="weekly">{{ enumLabel('reportFrequency', 'weekly') }}</option>
              <option value="monthly">{{ enumLabel('reportFrequency', 'monthly') }}</option>
            </select>
          </Field>

          <Field
            :label="t('reportedIssues.scheduleDialog.fields.nextRun')"
            html-for="schedule-next-run"
            required
            :error="scheduleErrors.next_run"
          >
            <input
              id="schedule-next-run"
              v-model="scheduleForm.next_run"
              type="datetime-local"
              :class="controlClasses"
              :aria-invalid="scheduleErrors.next_run ? true : undefined"
              @input="clearScheduleError('next_run')"
            />
          </Field>
        </div>

        <Field
          :label="t('reportedIssues.scheduleDialog.fields.recipients')"
          html-for="schedule-recipients"
          required
          :hint="t('reportedIssues.scheduleDialog.recipientsHint')"
          :error="scheduleErrors.recipients"
        >
          <input
            id="schedule-recipients"
            v-model="scheduleForm.recipients"
            type="text"
            :placeholder="t('reportedIssues.scheduleDialog.recipientsPlaceholder')"
            :class="controlClasses"
            :aria-invalid="scheduleErrors.recipients ? true : undefined"
            @input="clearScheduleError('recipients')"
          />
        </Field>

        <label for="schedule-active" class="flex items-center gap-2.5 text-sm text-fg">
          <input
            id="schedule-active"
            v-model="scheduleForm.is_active"
            type="checkbox"
            class="size-4 rounded border-line accent-accent"
          />
          {{ t('reportedIssues.scheduleDialog.activeLabel') }}
        </label>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="scheduleSaving" @click="closeScheduleDialog">
            {{ t('reportedIssues.cancel') }}
          </Button>
          <Button type="submit" form="schedule-form" :loading="scheduleSaving">
            {{
              scheduleDialogId
                ? t('reportedIssues.saveChanges')
                : t('reportedIssues.scheduleDialog.create')
            }}
          </Button>
        </div>
      </template>
    </Popup>
  </Popup>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  Boxes,
  CalendarClock,
  ChartColumn,
  CheckCircle2,
  CircleAlert,
  Clock,
  Factory,
  Pencil,
  Plus,
  Search,
  Trash2,
  Workflow,
  X,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Tabs from '@/ui/Tabs.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import StatCard from '@/ui/StatCard.vue'
import Field from '@/ui/Field.vue'
import BilingualField from '@/ui/BilingualField.vue'
import TranslationTabs from '@/ui/TranslationTabs.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()
const { date: formatDate, dateTime: formatDateTime } = useFormatters()

const REPORTS_URL = `${baseApiUrl}/reports`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface IssueRow {
  id: number
  category: string
  category_ar?: string
  affected_item: string
  affected_item_ar?: string
  priority: string
  /** Missing from the list endpoint; loaded on demand for editing. */
  description?: string
  description_ar?: string
  created_at: string
  status?: string
}

interface ProductionRow {
  production_line: string
  production_line_ar?: string
  total_orders: number
  completed_orders: number
  completion_rate: string | number
  average_duration?: string
  delayed_orders: number
}

interface WorkflowRow {
  workflow: { id: number; name: string; name_ar?: string }
  total_stages: number
  avg_stage_duration: number
  total_inspection_points: number
  longest_stage?: { name: string; name_ar?: string; duration: number }
}

interface OrderRow {
  status: string
  count: number
  total_quantity: number
}

interface StageRow {
  workflow_name: string
  workflow_name_ar?: string
  stage_name: string
  stage_name_ar?: string
  avg_duration_minutes: number
  avg_duration_seconds: number
  min_duration_minutes: number
  min_duration_seconds: number
  max_duration_minutes: number
  max_duration_seconds: number
}

interface ScheduleRow {
  id: number
  report_type: string
  frequency: string
  recipients: string
  next_run: string
  is_active: boolean
}

interface IssueForm {
  category: string
  categoryAr: string
  affected_item: string
  affectedItemAr: string
  priority: string
  description: string
  descriptionAr: string
}

interface ScheduleForm {
  report_type: string
  frequency: string
  recipients: string
  next_run: string
  is_active: boolean
}

defineProps<{
  showReportedIssuesPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits<{
  (event: 'update:showReportedIssuesPopup', value: boolean): void
}>()

const tabs = computed<TabItem[]>(() => [
  { label: t('reportedIssues.tabs.issues'), value: 'issues' },
  { label: t('reportedIssues.tabs.production'), value: 'production' },
  { label: t('reportedIssues.tabs.workflow'), value: 'workflow' },
  { label: t('reportedIssues.tabs.orders'), value: 'orders' },
  { label: t('reportedIssues.tabs.stages'), value: 'stages' },
  { label: t('reportedIssues.tabs.scheduled'), value: 'scheduled' },
])

const activeTab = ref('issues')

const setTab = (value: string) => {
  activeTab.value = value
  if (value === 'production') fetchProduction()
  else if (value === 'workflow') fetchWorkflow()
  else if (value === 'orders') fetchOrders()
  else if (value === 'stages') fetchStages()
  else if (value === 'scheduled') fetchScheduled()
}

/* ---------------------------------- Issues --------------------------------- */

const issues = ref<IssueRow[]>([])
const issuesLoading = ref(false)
const issuesError = ref('')
const searchQuery = ref('')
const statusFilter = ref('all')

const showIssueDialog = ref(false)
const issueDialogId = ref<number | null>(null)
const editingId = ref<number | null>(null)
const issueSaving = ref(false)
const issueErrors = ref<Record<string, string>>({})
const issueForm = reactive<IssueForm>({
  category: '',
  categoryAr: '',
  affected_item: '',
  affectedItemAr: '',
  priority: '',
  description: '',
  descriptionAr: '',
})

const ISSUE_CATEGORIES = ['Equipment', 'Production', 'Quality', 'Maintenance']

const priorities = computed(() => [
  { value: 'low' },
  { value: 'medium' },
  { value: 'high' },
  { value: 'critical' },
])

const priorityDot: Record<string, string> = {
  low: 'bg-success',
  medium: 'bg-warning',
  high: 'bg-danger',
  critical: 'bg-danger',
}

const issueStatus = (issue: IssueRow) => issue.status || 'Active'

const categoryLabel = (issue: IssueRow) => {
  const localized = pickLocalized(issue.category, issue.category_ar)
  if (localized !== issue.category) return localized
  return ISSUE_CATEGORIES.includes(issue.category)
    ? enumLabel('issueCategory', issue.category)
    : issue.category
}

const hasIssueFilters = computed(
  () => searchQuery.value.trim() !== '' || statusFilter.value !== 'all',
)

const filteredIssues = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  return issues.value.filter((issue) => {
    if (
      statusFilter.value !== 'all' &&
      issueStatus(issue).toLowerCase() !== statusFilter.value.toLowerCase()
    ) {
      return false
    }
    if (!query) return true
    return [
      issue.category,
      issue.category_ar,
      issue.affected_item,
      issue.affected_item_ar,
      issue.description,
      issue.description_ar,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
  })
})

const priorityTone = (priority: string): BadgeTone => {
  switch ((priority || '').toLowerCase()) {
    case 'critical':
    case 'high':
      return 'danger'
    case 'medium':
      return 'warning'
    case 'low':
      return 'success'
    default:
      return 'neutral'
  }
}

const clearIssueFilters = () => {
  searchQuery.value = ''
  statusFilter.value = 'all'
}

const fetchIssues = async () => {
  issuesLoading.value = true
  issuesError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/issues/`)
    issues.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching issues:', error)
    issuesError.value = t('reportedIssues.issues.loadFailed')
  } finally {
    issuesLoading.value = false
  }
}

const openNewIssue = () => {
  issueDialogId.value = null
  issueForm.category = ''
  issueForm.categoryAr = ''
  issueForm.affected_item = ''
  issueForm.affectedItemAr = ''
  issueForm.priority = ''
  issueForm.description = ''
  issueForm.descriptionAr = ''
  issueErrors.value = {}
  showIssueDialog.value = true
}

const openEditIssue = async (issue: IssueRow) => {
  if (editingId.value) return
  editingId.value = issue.id
  try {
    // The list endpoint omits `description`, so the full record is loaded before
    // the form opens — otherwise saving would wipe the existing description.
    const { data } = await axios.get(`${REPORTS_URL}/issues/${issue.id}/`)
    issueDialogId.value = issue.id
    issueForm.category = data.category ?? ''
    issueForm.categoryAr = data.category_ar ?? ''
    issueForm.affected_item = data.affected_item ?? ''
    issueForm.affectedItemAr = data.affected_item_ar ?? ''
    issueForm.priority = data.priority ?? ''
    issueForm.description = data.description ?? ''
    issueForm.descriptionAr = data.description_ar ?? ''
    issueErrors.value = {}
    showIssueDialog.value = true
  } catch (error) {
    console.error('Error loading issue:', error)
    toast.error(
      t('reportedIssues.issueDialog.toasts.loadFailed'),
      t('reportedIssues.issueDialog.toasts.tryAgain'),
    )
  } finally {
    editingId.value = null
  }
}

const closeIssueDialog = () => {
  showIssueDialog.value = false
  issueErrors.value = {}
}

const clearIssueError = (field: string) => {
  delete issueErrors.value[field]
}

const validateIssue = () => {
  issueErrors.value = {}
  if (!issueForm.category) {
    issueErrors.value.category = t('reportedIssues.issueDialog.errors.category')
  }
  if (!issueForm.affected_item.trim()) {
    issueErrors.value.affected_item = t('reportedIssues.issueDialog.errors.affectedItem')
  }
  if (!issueForm.priority) {
    issueErrors.value.priority = t('reportedIssues.issueDialog.errors.priority')
  }
  if (!issueForm.description.trim()) {
    issueErrors.value.description = t('reportedIssues.issueDialog.errors.description')
  }
  return Object.keys(issueErrors.value).length === 0
}

const submitIssue = async () => {
  if (issueSaving.value) return
  if (!validateIssue()) {
    toast.error(
      t('reportedIssues.issueDialog.errors.checkFields'),
      t('reportedIssues.issueDialog.errors.missingDetails'),
    )
    return
  }

  issueSaving.value = true
  const payload = {
    category: issueForm.category,
    category_ar: issueForm.categoryAr.trim(),
    affected_item: issueForm.affected_item.trim(),
    affected_item_ar: issueForm.affectedItemAr.trim(),
    priority: issueForm.priority,
    description: issueForm.description.trim(),
    description_ar: issueForm.descriptionAr.trim(),
  }

  try {
    if (issueDialogId.value) {
      const { data } = await axios.put(`${REPORTS_URL}/issues/${issueDialogId.value}/`, payload)
      const index = issues.value.findIndex((issue) => issue.id === issueDialogId.value)
      if (index !== -1) issues.value[index] = data
      toast.success(
        t('reportedIssues.issueDialog.toasts.updated'),
        pickLocalized(payload.affected_item, payload.affected_item_ar),
      )
    } else {
      const { data } = await axios.post(`${REPORTS_URL}/issues/`, payload)
      issues.value.unshift(data)
      toast.success(
        t('reportedIssues.issueDialog.toasts.reported'),
        pickLocalized(payload.affected_item, payload.affected_item_ar),
      )
    }
    showIssueDialog.value = false
  } catch (error: any) {
    console.error('Error saving issue:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
        issueErrors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
    }
    toast.error(
      t('reportedIssues.issueDialog.toasts.saveFailed'),
      t('validation.fixErrors'),
    )
  } finally {
    issueSaving.value = false
  }
}

const deleteIssue = async (issue: IssueRow) => {
  const confirmed = await confirmAction({
    title: t('reportedIssues.issueDialog.deleteTitle'),
    message: t('reportedIssues.issueDialog.deleteMessage', {
      id: issue.id,
      category: categoryLabel(issue),
      item: pickLocalized(issue.affected_item, issue.affected_item_ar),
    }),
    confirmLabel: t('reportedIssues.issueDialog.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = issues.value.findIndex((row) => row.id === issue.id)
  if (index === -1) return
  const removed = issues.value[index]
  issues.value.splice(index, 1)

  try {
    await axios.delete(`${REPORTS_URL}/issues/${issue.id}/`)
    toast.success(t('reportedIssues.issueDialog.toasts.deleted'), `#${issue.id}`)
  } catch (error) {
    console.error('Error deleting issue:', error)
    if (removed) issues.value.splice(index, 0, removed)
    toast.error(
      t('reportedIssues.issueDialog.toasts.deleteFailed'),
      t('reportedIssues.issueDialog.toasts.restored'),
    )
  }
}

/* ------------------------------- Production ------------------------------- */

const productionData = ref<ProductionRow[]>([])
const productionLoading = ref(false)
const productionError = ref('')

const fetchProduction = async () => {
  productionLoading.value = true
  productionError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/production/performance/`)
    productionData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching production performance:', error)
    productionError.value = t('reportedIssues.production.loadFailed')
  } finally {
    productionLoading.value = false
  }
}

const completionRate = (row: ProductionRow) => {
  const rate = Number(row.completion_rate)
  return Number.isFinite(rate) ? Math.round(rate) : 0
}

const productionTotals = computed(() => {
  const orders = productionData.value.reduce((sum, row) => sum + (row.total_orders || 0), 0)
  const completed = productionData.value.reduce((sum, row) => sum + (row.completed_orders || 0), 0)
  const delayed = productionData.value.reduce((sum, row) => sum + (row.delayed_orders || 0), 0)
  const rate = orders ? Math.round((completed / orders) * 1000) / 10 : 0
  return { orders, completed, delayed, rate }
})

/* -------------------------------- Workflow -------------------------------- */

const workflowData = ref<WorkflowRow[]>([])
const workflowLoading = ref(false)
const workflowError = ref('')

const fetchWorkflow = async () => {
  workflowLoading.value = true
  workflowError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/workflow/analysis/`)
    workflowData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching workflow analysis:', error)
    workflowError.value = t('reportedIssues.workflow.loadFailed')
  } finally {
    workflowLoading.value = false
  }
}

/* --------------------------------- Orders --------------------------------- */

const orderData = ref<OrderRow[]>([])
const orderLoading = ref(false)
const orderError = ref('')

const fetchOrders = async () => {
  orderLoading.value = true
  orderError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/orders/status/`)
    orderData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching order status:', error)
    orderError.value = t('reportedIssues.orders.loadFailed')
  } finally {
    orderLoading.value = false
  }
}

const orderTotals = computed(() => ({
  statuses: orderData.value.length,
  orders: orderData.value.reduce((sum, row) => sum + (row.count || 0), 0),
  quantity: orderData.value.reduce((sum, row) => sum + (row.total_quantity || 0), 0),
}))

const orderStatusTone = (status: string): BadgeTone => {
  switch ((status || '').toLowerCase()) {
    case 'completed':
      return 'success'
    case 'in progress':
      return 'info'
    case 'pending':
      return 'warning'
    case 'cancelled':
    case 'delayed':
      return 'danger'
    default:
      return 'neutral'
  }
}

/* --------------------------------- Stages --------------------------------- */

const stageData = ref<StageRow[]>([])
const stageLoading = ref(false)
const stageError = ref('')
const workflowFilter = ref('')

const fetchStages = async () => {
  stageLoading.value = true
  stageError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/stages/durations/`)
    stageData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching stage durations:', error)
    stageError.value = t('reportedIssues.stages.loadFailed')
  } finally {
    stageLoading.value = false
  }
}

const filteredStageData = computed(() => {
  const filter = workflowFilter.value.trim().toLowerCase()
  if (!filter) return stageData.value
  return stageData.value.filter(
    (row) =>
      row.workflow_name.toLowerCase().includes(filter) ||
      row.stage_name.toLowerCase().includes(filter),
  )
})

/* ---------------------------- Scheduled reports ---------------------------- */

const scheduledData = ref<ScheduleRow[]>([])
const scheduledLoading = ref(false)
const scheduledError = ref('')
const showScheduleDialog = ref(false)
const scheduleDialogId = ref<number | null>(null)
const scheduleSaving = ref(false)
const scheduleErrors = ref<Record<string, string>>({})
const scheduleForm = reactive<ScheduleForm>({
  report_type: 'production_performance',
  frequency: 'weekly',
  recipients: '',
  next_run: defaultNextRun(),
  is_active: true,
})

const reportTypeLabel = (value: string) => enumLabel('reportType', value)
const frequencyLabel = (value: string) => enumLabel('reportFrequency', value)

function defaultNextRun() {
  const next = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000)
  const offset = next.getTimezoneOffset() * 60_000
  return new Date(next.getTime() - offset).toISOString().slice(0, 16)
}

const fetchScheduled = async () => {
  scheduledLoading.value = true
  scheduledError.value = ''
  try {
    const { data } = await axios.get(`${REPORTS_URL}/scheduled/`)
    scheduledData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching scheduled reports:', error)
    scheduledError.value = t('reportedIssues.scheduled.loadFailed')
  } finally {
    scheduledLoading.value = false
  }
}

const openNewSchedule = () => {
  scheduleDialogId.value = null
  scheduleForm.report_type = 'production_performance'
  scheduleForm.frequency = 'weekly'
  scheduleForm.recipients = ''
  scheduleForm.next_run = defaultNextRun()
  scheduleForm.is_active = true
  scheduleErrors.value = {}
  showScheduleDialog.value = true
}

const openEditSchedule = (report: ScheduleRow) => {
  scheduleDialogId.value = report.id
  scheduleForm.report_type = report.report_type
  scheduleForm.frequency = report.frequency
  scheduleForm.recipients = report.recipients
  scheduleForm.next_run = report.next_run.slice(0, 16)
  scheduleForm.is_active = report.is_active
  scheduleErrors.value = {}
  showScheduleDialog.value = true
}

const closeScheduleDialog = () => {
  showScheduleDialog.value = false
  scheduleErrors.value = {}
}

const clearScheduleError = (field: string) => {
  delete scheduleErrors.value[field]
}

const validateSchedule = () => {
  scheduleErrors.value = {}
  if (!scheduleForm.report_type) {
    scheduleErrors.value.report_type = t('reportedIssues.scheduleDialog.errors.report')
  }
  if (!scheduleForm.frequency) {
    scheduleErrors.value.frequency = t('reportedIssues.scheduleDialog.errors.frequency')
  }
  if (!scheduleForm.recipients.trim()) {
    scheduleErrors.value.recipients = t('reportedIssues.scheduleDialog.errors.recipients')
  }
  if (!scheduleForm.next_run) {
    scheduleErrors.value.next_run = t('reportedIssues.scheduleDialog.errors.nextRun')
  }
  return Object.keys(scheduleErrors.value).length === 0
}

const submitSchedule = async () => {
  if (scheduleSaving.value) return
  if (!validateSchedule()) {
    toast.error(
      t('reportedIssues.scheduleDialog.errors.checkFields'),
      t('reportedIssues.scheduleDialog.errors.missingDetails'),
    )
    return
  }

  scheduleSaving.value = true
  const payload = {
    report_type: scheduleForm.report_type,
    frequency: scheduleForm.frequency,
    recipients: scheduleForm.recipients.trim(),
    next_run: scheduleForm.next_run,
    is_active: scheduleForm.is_active,
  }

  try {
    if (scheduleDialogId.value) {
      const { data } = await axios.put(
        `${REPORTS_URL}/scheduled/${scheduleDialogId.value}/`,
        payload,
      )
      const index = scheduledData.value.findIndex((row) => row.id === scheduleDialogId.value)
      if (index !== -1) scheduledData.value[index] = data
      toast.success(
        t('reportedIssues.scheduleDialog.toasts.updated'),
        reportTypeLabel(payload.report_type),
      )
    } else {
      const { data } = await axios.post(`${REPORTS_URL}/scheduled/`, payload)
      scheduledData.value.unshift(data)
      toast.success(
        t('reportedIssues.scheduleDialog.toasts.created'),
        reportTypeLabel(payload.report_type),
      )
    }
    showScheduleDialog.value = false
  } catch (error: any) {
    console.error('Error saving scheduled report:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
        scheduleErrors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
    }
    toast.error(
      t('reportedIssues.scheduleDialog.toasts.saveFailed'),
      t('validation.fixErrors'),
    )
  } finally {
    scheduleSaving.value = false
  }
}

const deleteSchedule = async (report: ScheduleRow) => {
  const label = reportTypeLabel(report.report_type)
  const confirmed = await confirmAction({
    title: t('reportedIssues.scheduled.deleteTitle'),
    message: t('reportedIssues.scheduled.deleteMessage', {
      label,
      frequency: frequencyLabel(report.frequency),
    }),
    confirmLabel: t('reportedIssues.scheduled.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = scheduledData.value.findIndex((row) => row.id === report.id)
  if (index === -1) return
  const removed = scheduledData.value[index]
  scheduledData.value.splice(index, 1)

  try {
    await axios.delete(`${REPORTS_URL}/scheduled/${report.id}/`)
    toast.success(t('reportedIssues.scheduled.toasts.deleted'), label)
  } catch (error) {
    console.error('Error deleting scheduled report:', error)
    if (removed) scheduledData.value.splice(index, 0, removed)
    toast.error(
      t('reportedIssues.scheduled.toasts.deleteFailed'),
      t('reportedIssues.scheduled.toasts.restored'),
    )
  }
}

/* --------------------------------- Helpers --------------------------------- */

const minutesLabel = (value: number) =>
  t('reportedIssues.units.minutes', { value: Number(value) })

const formatMinutes = (minutes?: number) => {
  const value = Number(minutes)
  if (!Number.isFinite(value)) return '—'
  if (value <= 0) return minutesLabel(0)
  const hours = Math.floor(value / 60)
  const rest = Math.round(value % 60)
  if (hours === 0) return minutesLabel(rest)
  if (rest === 0) return t('reportedIssues.units.hours', { value: hours })
  return `${t('reportedIssues.units.hours', { value: hours })} ${minutesLabel(rest)}`
}

const secondsLabel = (value: number) =>
  t('reportedIssues.units.seconds', { value: Number(value) })

const formatDjangoDuration = (value?: string) => {
  if (!value) return '—'
  const match = /^(?:(\d+)\s+days?,\s*)?(\d+):(\d{2}):(\d{2})/.exec(value)
  if (!match) return value
  const days = Number(match[1] ?? 0)
  const hours = Number(match[2] ?? 0)
  const minutes = Number(match[3] ?? 0)
  const parts: string[] = []
  if (days) parts.push(t('reportedIssues.units.days', { value: days }))
  if (hours) parts.push(t('reportedIssues.units.hours', { value: hours }))
  if (minutes) parts.push(minutesLabel(minutes))
  return parts.length ? parts.join(' ') : minutesLabel(0)
}

onMounted(() => {
  fetchIssues()
})
</script>
