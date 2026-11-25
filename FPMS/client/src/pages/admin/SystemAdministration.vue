<template>
  <div>
    <PageHeader
      :title="t('administration.title')"
      :description="t('administration.description')"
    >
      <template #actions>
        <Button variant="secondary" size="sm" :loading="healthLoading" @click="fetchHealthMetrics">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          {{ t('administration.refreshHealth') }}
        </Button>
      </template>
    </PageHeader>

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4">
      <!-- ─── System health ───────────────────────────────────────────── -->
      <div v-if="current === 'system'" class="grid gap-4 lg:grid-cols-2">
        <Card
          :title="t('administration.health.title')"
          :subtitle="t('administration.health.subtitle')"
        >
          <template #actions>
            <Badge :tone="healthTone" dot>{{ healthLabel }}</Badge>
          </template>

          <div v-if="healthLoading && !healthMetrics.timestamp" class="grid gap-3 sm:grid-cols-2">
            <div
              v-for="n in 4"
              :key="n"
              class="animate-pulse rounded-card border border-line bg-surface-muted p-3"
              aria-hidden="true"
            >
              <div class="h-3 w-1/2 rounded bg-line" />
              <div class="mt-2 h-5 w-1/3 rounded bg-line" />
            </div>
          </div>

          <div
            v-else-if="healthError"
            role="alert"
            class="flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
          >
            <p class="flex items-start gap-2">
              <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              <span>{{ t('administration.health.loadFailed') }}</span>
            </p>
            <Button variant="secondary" size="sm" @click="fetchHealthMetrics">
              {{ t('administration.retry') }}
            </Button>
          </div>

          <template v-else>
            <dl class="grid gap-3 sm:grid-cols-2">
              <div
                v-for="metric in healthRows"
                :key="metric.label"
                class="rounded-card border border-line bg-surface-muted/60 p-3"
              >
                <dt class="flex items-center gap-2 text-xs text-fg-subtle">
                  <component
                    :is="metric.icon"
                    class="size-3.5 shrink-0"
                    aria-hidden="true"
                  />
                  {{ metric.label }}
                </dt>
                <dd
                  class="tabular mt-1 text-lg font-semibold"
                  :class="metric.danger ? 'text-danger' : 'text-fg'"
                >
                  {{ metric.value }}
                </dd>
                <div
                  v-if="metric.percent !== undefined"
                  class="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-line"
                  role="meter"
                  :aria-valuenow="metric.percent"
                  aria-valuemin="0"
                  aria-valuemax="100"
                  :aria-label="
                    t('administration.health.meterLabel', {
                      label: metric.label,
                      value: metric.percent,
                    })
                  "
                >
                  <div
                    class="h-full rounded-full transition-[width] duration-300"
                    :class="metric.danger ? 'bg-danger' : 'bg-accent'"
                    :style="{ width: `${Math.min(metric.percent, 100)}%` }"
                  />
                </div>
              </div>
            </dl>

            <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
              {{
                t('administration.health.lastUpdated', {
                  value: formatDateTime(healthMetrics.timestamp),
                })
              }}
            </p>
          </template>
        </Card>

        <Card
          :title="t('administration.rum.title')"
          :subtitle="t('administration.rum.subtitle', { days: rumSummary.window_days })"
        >
          <template #actions>
            <Button variant="ghost" size="sm" :loading="rumLoading" @click="fetchRumSummary">
              {{ t('administration.refresh') }}
            </Button>
          </template>

          <p v-if="!rumSummary.sample_count" class="py-6 text-center text-sm text-fg-muted">
            {{ t('administration.rum.empty') }}
          </p>

          <template v-else>
            <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div
                v-for="metric in rumCards"
                :key="metric.name"
                class="rounded-card border border-line bg-surface-muted/60 p-3"
              >
                <p class="text-xs text-fg-subtle">{{ metric.name }}</p>
                <p :class="['tabular mt-1 text-sm font-semibold', metric.color]">
                  {{ metric.value }}
                </p>
              </div>
              <div class="rounded-card border border-line bg-surface-muted/60 p-3">
                <p class="text-xs text-fg-subtle">{{ t('administration.rum.samples') }}</p>
                <p class="tabular mt-1 text-sm font-semibold text-fg">
                  {{ rumSummary.sample_count }}
                </p>
              </div>
            </div>

            <details v-if="rumSummary.pages.length" class="mt-4">
              <summary
                class="cursor-pointer rounded-control text-sm font-medium text-fg-muted hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              >
                {{ t('administration.rum.topPages') }}
              </summary>
              <div class="mt-2 hidden overflow-x-auto rounded-card border border-line 2xl:block">
                <table class="w-full text-start text-sm">
                  <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                    <tr>
                      <th scope="col" class="px-3 py-2 font-semibold">
                        {{ t('administration.rum.columns.page') }}
                      </th>
                      <th scope="col" class="px-3 py-2 font-semibold">LCP</th>
                      <th scope="col" class="px-3 py-2 font-semibold">CLS</th>
                      <th scope="col" class="px-3 py-2 font-semibold">INP</th>
                      <th scope="col" class="px-3 py-2 text-end font-semibold">
                        {{ t('administration.rum.columns.count') }}
                      </th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-line">
                    <tr v-for="page in rumSummary.pages" :key="page.page_path">
                      <td class="max-w-[14rem] truncate px-3 py-2 text-fg">{{ page.page_path }}</td>
                      <td class="px-3 py-2 text-fg-muted tabular-nums">
                        {{ formatVital('LCP', page.lcp_p75) }}
                      </td>
                      <td class="px-3 py-2 text-fg-muted tabular-nums">
                        {{ formatVital('CLS', page.cls_p75) }}
                      </td>
                      <td class="px-3 py-2 text-fg-muted tabular-nums">
                        {{ formatVital('INP', page.inp_p75) }}
                      </td>
                      <td class="px-3 py-2 text-end text-fg-muted tabular-nums">
                        {{ page.count }}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <ul class="mt-2 grid gap-2 2xl:hidden">
                <li
                  v-for="page in rumSummary.pages"
                  :key="page.page_path"
                  class="rounded-card border border-line bg-surface-muted/50 px-3 py-2"
                >
                  <p class="truncate text-xs font-medium text-fg">{{ page.page_path }}</p>
                  <dl class="mt-1.5 grid grid-cols-4 gap-2 text-[11px]">
                    <div>
                      <dt class="text-fg-subtle">LCP</dt>
                      <dd class="tabular-nums text-fg-muted">
                        {{ formatVital('LCP', page.lcp_p75) }}
                      </dd>
                    </div>
                    <div>
                      <dt class="text-fg-subtle">CLS</dt>
                      <dd class="tabular-nums text-fg-muted">
                        {{ formatVital('CLS', page.cls_p75) }}
                      </dd>
                    </div>
                    <div>
                      <dt class="text-fg-subtle">INP</dt>
                      <dd class="tabular-nums text-fg-muted">
                        {{ formatVital('INP', page.inp_p75) }}
                      </dd>
                    </div>
                    <div class="text-end">
                      <dt class="text-fg-subtle">{{ t('administration.rum.columns.count') }}</dt>
                      <dd class="tabular-nums text-fg">{{ page.count }}</dd>
                    </div>
                  </dl>
                </li>
              </ul>
            </details>
          </template>
        </Card>
      </div>

      <!-- ─── Activity log ────────────────────────────────────────────── -->
      <div
        v-else-if="current === 'activity'"
        class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5"
      >
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div class="relative w-full sm:w-64">
              <label for="activity-search" class="sr-only">
                {{ t('administration.activity.searchLabel') }}
              </label>
              <Search
                class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="activity-search"
                v-model="logSearch"
                type="search"
                :placeholder="t('administration.activity.searchPlaceholder')"
                :class="searchControlClasses"
                @input="onSearchInput"
              />
            </div>

            <div class="w-full sm:w-40">
              <label for="activity-action" class="sr-only">
                {{ t('administration.activity.filterLabel') }}
              </label>
              <select
                id="activity-action"
                v-model="logFilter"
                :class="controlClasses"
                @change="fetchActivityLogs(1)"
              >
                <option value="all">{{ t('administration.activity.allActions') }}</option>
                <option value="login">{{ enumLabel('activityAction', 'login') }}</option>
              </select>
            </div>
          </div>

          <Button
            variant="secondary"
            class="w-full shrink-0 sm:w-auto"
            :loading="logsLoading"
            @click="fetchActivityLogs(currentPage)"
          >
            <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
            {{ t('administration.refresh') }}
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="logsLoading">{{ t('administration.activity.loading') }}</template>
            <template v-else-if="logsError">
              {{ t('administration.activity.unavailable') }}
            </template>
            <template v-else>
              {{
                t('administration.activity.showing', {
                  shown: activityLogs.length,
                  total: logsTotal,
                })
              }}
              <template v-if="totalPages > 1">
                ·
                {{
                  t('administration.activity.pageOf', {
                    page: currentPage,
                    pages: totalPages,
                  })
                }}
              </template>
            </template>
          </p>

          <Button
            v-if="hasLogFilters"
            variant="ghost"
            size="sm"
            @click="clearLogFilters"
          >
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            {{ t('administration.clearFilters') }}
          </Button>
        </div>

        <div
          v-if="logsError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ t('administration.activity.loadFailed') }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="fetchActivityLogs(currentPage)">
            {{ t('administration.retry') }}
          </Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.activity.columns.user') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.activity.columns.action') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                    {{ t('administration.activity.columns.email') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('administration.activity.columns.ip') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.activity.columns.when') }}
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="logsLoading" :rows="3" :cols="5" />
                <tr v-else-if="!activityLogs.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="Activity"
                      :title="
                        hasLogFilters
                          ? t('administration.activity.emptyMatchTitle')
                          : t('administration.activity.emptyTitle')
                      "
                      :description="
                        hasLogFilters
                          ? t('administration.activity.emptyMatchHint')
                          : t('administration.activity.emptyHint')
                      "
                    >
                      <Button
                        v-if="hasLogFilters"
                        variant="secondary"
                        size="sm"
                        @click="clearLogFilters"
                      >
                        {{ t('administration.clearFilters') }}
                      </Button>
                    </EmptyState>
                  </td>
                </tr>
                <tr
                  v-for="activity in activityLogs"
                  v-else
                  :key="activity.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">
                      {{ activity.user || t('administration.activity.unknownUser') }}
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle tabular-nums">
                      #{{ activity.id }} ·
                      {{ activity.model || t('administration.activity.system') }}
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle lg:hidden">
                      {{ activity.details?.email || t('administration.activity.noEmail') }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="actionTone(activity.action)" dot>
                      {{ enumLabel('activityAction', activity.action) }}
                    </Badge>
                  </td>
                  <td class="hidden max-w-[16rem] px-3 py-3 lg:table-cell">
                    <p class="truncate text-fg-muted">{{ activity.details?.email || '—' }}</p>
                  </td>
                  <td
                    class="hidden px-3 py-3 font-mono text-xs text-fg-muted xl:table-cell tabular-nums"
                  >
                    {{ activity.ip_address || '—' }}
                  </td>
                  <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                    {{ formatDateTime(activity.timestamp) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="md:hidden">
            <div v-if="logsLoading" class="grid gap-3" aria-hidden="true">
              <div
                v-for="n in 3"
                :key="n"
                class="animate-pulse rounded-card border border-line bg-surface p-4"
              >
                <div class="h-4 w-1/3 rounded bg-line" />
                <div class="mt-2 h-3 w-2/3 rounded bg-line" />
                <div class="mt-4 h-3 w-1/2 rounded bg-line" />
              </div>
            </div>

            <EmptyState
              v-else-if="!activityLogs.length"
              :icon="Activity"
              :title="
                hasLogFilters
                  ? t('administration.activity.emptyMatchTitle')
                  : t('administration.activity.emptyTitle')
              "
              :description="
                hasLogFilters
                  ? t('administration.activity.emptyMatchHint')
                  : t('administration.activity.emptyHint')
              "
            >
              <Button v-if="hasLogFilters" variant="secondary" size="sm" @click="clearLogFilters">
                {{ t('administration.clearFilters') }}
              </Button>
            </EmptyState>

            <ul v-else class="grid gap-3">
              <li
                v-for="activity in activityLogs"
                :key="activity.id"
                class="rounded-card border border-line bg-surface p-4"
              >
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="truncate text-sm font-semibold text-fg">
                      {{ activity.user || t('administration.activity.unknownUser') }}
                    </p>
                    <p class="mt-0.5 truncate text-xs text-fg-subtle">
                      {{ activity.details?.email || t('administration.activity.noEmail') }}
                    </p>
                  </div>
                  <Badge :tone="actionTone(activity.action)" dot>
                    {{ enumLabel('activityAction', activity.action) }}
                  </Badge>
                </div>
                <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <dt class="text-fg-subtle">{{ t('administration.activity.record') }}</dt>
                    <dd class="mt-0.5 font-medium text-fg tabular-nums">#{{ activity.id }}</dd>
                  </div>
                  <div>
                    <dt class="text-fg-subtle">{{ t('administration.activity.model') }}</dt>
                    <dd class="mt-0.5 font-medium text-fg">
                      {{ activity.model || t('administration.activity.system') }}
                    </dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">{{ t('administration.activity.columns.ip') }}</dt>
                    <dd class="mt-0.5 font-mono font-medium text-fg">
                      {{ activity.ip_address || '—' }}
                    </dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">{{ t('administration.activity.columns.when') }}</dt>
                    <dd class="mt-0.5 font-medium text-fg">
                      {{ formatDateTime(activity.timestamp) }}
                    </dd>
                  </div>
                </dl>
              </li>
            </ul>
          </div>

          <div
            v-if="totalPages > 1"
            class="mt-4 flex flex-col-reverse items-stretch gap-3 border-t border-line pt-4 sm:flex-row sm:items-center sm:justify-between"
          >
            <p class="text-xs text-fg-subtle tabular-nums">
              {{ t('administration.activity.pageOf', { page: currentPage, pages: totalPages }) }}
            </p>
            <div class="grid grid-cols-2 gap-2 sm:flex sm:items-center">
              <Button
                variant="secondary"
                size="sm"
                :disabled="currentPage === 1 || logsLoading"
                @click="fetchActivityLogs(currentPage - 1)"
              >
                {{ t('administration.activity.previous') }}
              </Button>
              <Button
                variant="secondary"
                size="sm"
                :disabled="currentPage >= totalPages || logsLoading"
                @click="fetchActivityLogs(currentPage + 1)"
              >
                {{ t('administration.activity.next') }}
              </Button>
            </div>
          </div>
        </div>
      </div>

      <!-- ─── Users ───────────────────────────────────────────────────── -->
      <div
        v-else-if="current === 'users'"
        class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5"
      >
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div class="relative w-full sm:w-64">
              <label for="user-search" class="sr-only">
                {{ t('administration.users.searchLabel') }}
              </label>
              <Search
                class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="user-search"
                v-model="userSearch"
                type="search"
                :placeholder="t('administration.users.searchPlaceholder')"
                :class="searchControlClasses"
              />
            </div>

            <div class="w-full sm:w-52">
              <label for="user-role" class="sr-only">
                {{ t('administration.users.roleFilterLabel') }}
              </label>
              <select id="user-role" v-model="userRoleFilter" :class="controlClasses">
                <option value="all">{{ t('administration.users.allRoles') }}</option>
                <option v-for="role in userRoles" :key="role" :value="role">
                  {{ roleLabel(role) }}
                </option>
              </select>
            </div>
          </div>

          <Button class="w-full shrink-0 sm:w-auto" @click="openCreateUserPopup">
            <template #icon><UserPlus class="size-4" aria-hidden="true" /></template>
            {{ t('administration.users.create') }}
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="usersLoading">{{ t('administration.users.loading') }}</template>
            <template v-else-if="usersError">
              {{ t('administration.users.unavailable') }}
            </template>
            <template v-else>
              {{
                t(
                  'administration.users.showing',
                  { shown: filteredUsers.length, total: users.length },
                  users.length,
                )
              }}
            </template>
          </p>

          <Button v-if="hasUserFilters" variant="ghost" size="sm" @click="clearUserFilters">
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            {{ t('administration.clearFilters') }}
          </Button>
        </div>

        <div
          v-if="usersError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ t('administration.users.loadFailed') }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="fetchUsers">
            {{ t('administration.retry') }}
          </Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.users.columns.name') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.users.columns.email') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                    {{ t('administration.users.columns.contact') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('administration.users.columns.department') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold sm:table-cell">
                    {{ t('administration.users.columns.role') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.users.columns.status') }}
                  </th>
                  <th scope="col" class="px-2 py-2.5 text-end font-semibold xl:px-3">
                    <span class="sr-only">{{ t('administration.users.columns.actions') }}</span>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="usersLoading" :rows="4" :cols="7" />
                <tr v-else-if="!filteredUsers.length">
                  <td colspan="7">
                    <EmptyState
                      :icon="Users"
                      :title="
                        hasUserFilters
                          ? t('administration.users.emptyMatchTitle')
                          : t('administration.users.emptyTitle')
                      "
                      :description="
                        hasUserFilters
                          ? t('administration.users.emptyMatchHint')
                          : t('administration.users.emptyHint')
                      "
                    >
                      <Button
                        v-if="hasUserFilters"
                        variant="secondary"
                        size="sm"
                        @click="clearUserFilters"
                      >
                        {{ t('administration.clearFilters') }}
                      </Button>
                      <Button v-else size="sm" @click="openCreateUserPopup">
                        {{ t('administration.users.create') }}
                      </Button>
                    </EmptyState>
                  </td>
                </tr>
                <tr
                  v-for="user in filteredUsers"
                  v-else
                  :key="user.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">{{ user.full_name }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle 2xl:hidden">
                      {{ user.contact_number || t('administration.users.noContact') }}
                    </p>
                  </td>
                  <td class="max-w-[16rem] px-3 py-3">
                    <p class="truncate text-fg-muted">{{ user.email }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">
                      {{ user.department || t('administration.users.noDepartment') }}
                    </p>
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted 2xl:table-cell">
                    {{ user.contact_number || '—' }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                    {{ user.department || '—' }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap sm:table-cell">
                    <Badge tone="neutral">{{ roleLabel(user.role_key || user.role) }}</Badge>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="user.account_status ? 'success' : 'neutral'" dot>
                      {{
                        user.account_status
                          ? t('enums.activeStatus.active')
                          : t('enums.activeStatus.inactive')
                      }}
                    </Badge>
                  </td>
                  <td class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="t('administration.users.editAria', { name: user.full_name })"
                        size="sm"
                        @click="openEditUserPopup(user)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="t('administration.users.deleteAria', { name: user.full_name })"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="deleteUser(user)"
                      >
                        <Trash2 class="size-4" aria-hidden="true" />
                      </IconButton>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="md:hidden">
            <div v-if="usersLoading" class="grid gap-3" aria-hidden="true">
              <div
                v-for="n in 3"
                :key="n"
                class="animate-pulse rounded-card border border-line bg-surface p-4"
              >
                <div class="h-4 w-1/3 rounded bg-line" />
                <div class="mt-2 h-3 w-2/3 rounded bg-line" />
                <div class="mt-4 h-3 w-1/2 rounded bg-line" />
              </div>
            </div>

            <EmptyState
              v-else-if="!filteredUsers.length"
              :icon="Users"
              :title="
                hasUserFilters
                  ? t('administration.users.emptyMatchTitle')
                  : t('administration.users.emptyTitle')
              "
              :description="
                hasUserFilters
                  ? t('administration.users.emptyMatchHint')
                  : t('administration.users.emptyHint')
              "
            >
              <Button v-if="hasUserFilters" variant="secondary" size="sm" @click="clearUserFilters">
                {{ t('administration.clearFilters') }}
              </Button>
              <Button v-else size="sm" @click="openCreateUserPopup">
                {{ t('administration.users.create') }}
              </Button>
            </EmptyState>

            <ul v-else class="grid gap-3">
              <li
                v-for="user in filteredUsers"
                :key="user.id"
                class="rounded-card border border-line bg-surface p-4"
              >
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="truncate text-sm font-semibold text-fg">{{ user.full_name }}</p>
                    <p class="mt-0.5 truncate text-xs text-fg-subtle">{{ user.email }}</p>
                  </div>
                  <Badge :tone="user.account_status ? 'success' : 'neutral'" dot>
                    {{
                      user.account_status
                        ? t('enums.activeStatus.active')
                        : t('enums.activeStatus.inactive')
                    }}
                  </Badge>
                </div>

                <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <dt class="text-fg-subtle">{{ t('administration.users.columns.role') }}</dt>
                    <dd class="mt-0.5 font-medium text-fg">
                      {{ roleLabel(user.role_key || user.role) }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-fg-subtle">
                      {{ t('administration.users.columns.department') }}
                    </dt>
                    <dd class="mt-0.5 font-medium text-fg">{{ user.department || '—' }}</dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">{{ t('administration.users.columns.contact') }}</dt>
                    <dd class="mt-0.5 font-medium text-fg tabular-nums">
                      {{ user.contact_number || '—' }}
                    </dd>
                  </div>
                </dl>

                <div class="mt-3 grid grid-cols-2 gap-2">
                  <Button variant="secondary" @click="openEditUserPopup(user)">
                    {{ t('actions.edit') }}
                  </Button>
                  <Button variant="danger" @click="deleteUser(user)">
                    {{ t('actions.delete') }}
                  </Button>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <!-- ─── Backup ──────────────────────────────────────────────────── -->
      <div v-else-if="current === 'backup'" class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="backupLoading">{{ t('administration.backup.working') }}</template>
            <template v-else-if="backupError">
              {{ t('administration.backup.unavailable') }}
            </template>
            <template v-else>
              {{
                t(
                  'administration.backup.available',
                  { count: backups.length },
                  backups.length,
                )
              }}
            </template>
          </p>

          <Button class="w-full shrink-0 sm:w-auto" :loading="backupLoading" @click="createBackup">
            <template #icon><Database class="size-4" aria-hidden="true" /></template>
            {{ t('administration.backup.create') }}
          </Button>
        </div>

        <div
          v-if="backupError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ backupError }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="fetchBackups">
            {{ t('administration.retry') }}
          </Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.backup.columns.backup') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('administration.backup.columns.created') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                    {{ t('administration.backup.columns.file') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('administration.backup.columns.status') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                    <span class="sr-only">{{ t('administration.backup.columns.actions') }}</span>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="backupLoading && !backups.length" :rows="3" :cols="5" />
                <tr v-else-if="!backups.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="DatabaseBackup"
                      :title="t('administration.backup.emptyTitle')"
                      :description="t('administration.backup.emptyHint')"
                    >
                      <Button size="sm" :loading="backupLoading" @click="createBackup">
                        {{ t('administration.backup.create') }}
                      </Button>
                    </EmptyState>
                  </td>
                </tr>
                <tr
                  v-for="backup in backups"
                  v-else
                  :key="backup.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg tabular-nums">#{{ backup.id }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle lg:hidden">
                      {{ formatDateTime(backup.created_at) }}
                    </p>
                  </td>
                  <td class="px-3 py-3 whitespace-nowrap text-fg-muted">
                    {{ formatDateTime(backup.created_at) }}
                  </td>
                  <td class="hidden max-w-[18rem] px-3 py-3 lg:table-cell">
                    <p class="truncate font-mono text-xs text-fg-muted">
                      fpms_backup_{{ backup.id }}.sql
                    </p>
                  </td>
                  <td class="hidden px-3 py-3 xl:table-cell">
                    <Badge :tone="backup.status === 'failed' ? 'danger' : 'success'" dot>
                      {{ enumLabel('backupStatus', backup.status || 'Ready') }}
                    </Badge>
                  </td>
                  <td class="px-3 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="t('administration.backup.downloadAria', { id: backup.id })"
                        size="sm"
                        @click="downloadBackup(backup.id)"
                      >
                        <Download class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="t('administration.backup.restoreAria', { id: backup.id })"
                        size="sm"
                        class="text-warning hover:bg-warning-soft"
                        @click="restoreBackup(backup.id)"
                      >
                        <RotateCcw class="size-4" aria-hidden="true" />
                      </IconButton>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="md:hidden">
            <EmptyState
              v-if="!backups.length && !backupLoading"
              :icon="DatabaseBackup"
              :title="t('administration.backup.emptyTitle')"
              :description="t('administration.backup.emptyHint')"
            >
              <Button size="sm" :loading="backupLoading" @click="createBackup">
                {{ t('administration.backup.create') }}
              </Button>
            </EmptyState>

            <ul v-else class="grid gap-3">
              <li
                v-for="backup in backups"
                :key="backup.id"
                class="rounded-card border border-line bg-surface p-4"
              >
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="text-sm font-semibold text-fg tabular-nums">#{{ backup.id }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle">
                      {{ formatDateTime(backup.created_at) }}
                    </p>
                  </div>
                  <Badge :tone="backup.status === 'failed' ? 'danger' : 'success'" dot>
                    {{ enumLabel('backupStatus', backup.status || 'Ready') }}
                  </Badge>
                </div>
                <p class="mt-2 truncate font-mono text-xs text-fg-muted">
                  fpms_backup_{{ backup.id }}.sql
                </p>
                <div class="mt-3 grid grid-cols-2 gap-2">
                  <Button variant="secondary" @click="downloadBackup(backup.id)">
                    {{ t('administration.backup.download') }}
                  </Button>
                  <Button variant="secondary" @click="restoreBackup(backup.id)">
                    {{ t('administration.backup.restore') }}
                  </Button>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <BrandingSettingsPanel v-else-if="current === 'branding'" />
    </div>

    <!-- Create / edit user -->
    <Popup
      :title="
        editingUserId
          ? t('administration.userForm.titleEdit')
          : t('administration.userForm.titleCreate')
      "
      size="md"
      :visible="showUserCrtPopup"
      @update:visible="closeUserForm"
    >
      <form id="user-form" class="space-y-4" novalidate @submit.prevent="submitUserForm">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('administration.userForm.fields.fullName')"
            html-for="user-full-name"
            required
            :error="userErrors.full_name"
          >
            <input
              id="user-full-name"
              v-model="userForm.full_name"
              type="text"
              maxlength="150"
              :placeholder="t('administration.userForm.placeholders.fullName')"
              :class="controlClasses"
              :aria-invalid="userErrors.full_name ? true : undefined"
              @input="clearUserError('full_name')"
            />
          </Field>

          <Field
            :label="t('administration.userForm.fields.email')"
            html-for="user-email"
            required
            :error="userErrors.email"
          >
            <input
              id="user-email"
              v-model="userForm.email"
              type="email"
              maxlength="254"
              :placeholder="t('administration.userForm.placeholders.email')"
              :class="controlClasses"
              :aria-invalid="userErrors.email ? true : undefined"
              @input="clearUserError('email')"
            />
          </Field>

          <Field
            :label="t('administration.userForm.fields.contact')"
            html-for="user-contact"
            :error="userErrors.contact_number"
          >
            <input
              id="user-contact"
              v-model="userForm.contact_number"
              type="tel"
              inputmode="tel"
              maxlength="32"
              :placeholder="t('administration.userForm.placeholders.contact')"
              :class="controlClasses"
              :aria-invalid="userErrors.contact_number ? true : undefined"
              @input="clearUserError('contact_number')"
            />
          </Field>

          <Field
            :label="t('administration.userForm.fields.department')"
            html-for="user-department"
            :error="userErrors.department"
          >
            <input
              id="user-department"
              v-model="userForm.department"
              type="text"
              maxlength="120"
              :placeholder="t('administration.userForm.placeholders.department')"
              :class="controlClasses"
              :aria-invalid="userErrors.department ? true : undefined"
              @input="clearUserError('department')"
            />
          </Field>

          <Field
            :label="t('administration.userForm.fields.role')"
            html-for="user-role-field"
            required
            :error="userErrors.role"
          >
            <select
              id="user-role-field"
              v-model="userForm.role"
              :class="controlClasses"
              :aria-invalid="userErrors.role ? true : undefined"
              @change="clearUserError('role')"
            >
              <option v-for="option in roleOptions" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </Field>

          <Field
            :label="t('administration.userForm.fields.status')"
            html-for="user-status"
            required
          >
            <select id="user-status" v-model="userForm.account_status" :class="controlClasses">
              <option :value="true">{{ t('enums.activeStatus.active') }}</option>
              <option :value="false">{{ t('enums.activeStatus.inactive') }}</option>
            </select>
          </Field>
        </div>

        <Field
          :label="
            editingUserId
              ? t('administration.userForm.fields.newPassword')
              : t('administration.userForm.fields.password')
          "
          html-for="user-password"
          :required="!editingUserId"
          :hint="editingUserId ? t('administration.userForm.passwordHint') : undefined"
          :error="userErrors.password"
        >
          <div class="relative">
            <input
              id="user-password"
              v-model="userForm.password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="new-password"
              :placeholder="t('administration.userForm.placeholders.password')"
              :class="[controlClasses, 'pe-12']"
              :aria-invalid="userErrors.password ? true : undefined"
              @input="clearUserError('password')"
            />
            <IconButton
              :label="
                showPassword
                  ? t('administration.userForm.hidePassword')
                  : t('administration.userForm.showPassword')
              "
              class="absolute top-1/2 end-1 -translate-y-1/2"
              @click="showPassword = !showPassword"
            >
              <EyeOff v-if="showPassword" class="size-4" aria-hidden="true" />
              <Eye v-else class="size-4" aria-hidden="true" />
            </IconButton>
          </div>
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingUser" @click="closeUserForm">
            {{ t('actions.cancel') }}
          </Button>
          <Button type="submit" form="user-form" :loading="savingUser">
            {{
              editingUserId
                ? t('administration.userForm.save')
                : t('administration.userForm.create')
            }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  Activity,
  CircleAlert,
  Cpu,
  Database,
  DatabaseBackup,
  Download,
  Eye,
  EyeOff,
  HardDrive,
  MemoryStick,
  Palette,
  Pencil,
  RefreshCw,
  RotateCcw,
  Search,
  Timer,
  Trash2,
  UserPlus,
  Users,
  X,
} from '@lucide/vue'
import PageHeader from '@/layouts/PageHeader.vue'
import BrandingSettingsPanel from '@/pages/admin/BrandingSettingsPanel.vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import Card from '@/ui/Card.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import Tabs from '@/ui/Tabs.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { useTabQuery } from '@/composables/useTabQuery'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { adminApiUrl } from '@/api'
import { enumLabel, roleLabel } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()
const { dateTime: formatDateTime } = useFormatters()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface User {
  id: number
  full_name: string
  email: string
  contact_number: string
  department: string | null
  role: string
  role_key?: string | null
  account_status: boolean
}

interface ActivityLog {
  id: number
  user: string | null
  action: string
  model: string
  object_id: string
  details: {
    email?: string
  } | null
  ip_address: string
  timestamp: string
}

interface Backup {
  id: number
  name?: string
  created_at: string
  status: string
}

interface HealthMetrics {
  cpu_usage: number
  memory_usage: number
  disk_usage: number
  disk_space: number
  response_time: number
  timestamp: string
}

interface RumMetricSummary {
  name: string
  count: number
  median: number
  p75: number
  p95: number
  average: number
  ratings: { good: number; needs_improvement: number; poor: number }
}

interface RumPageSummary {
  page_path: string
  count: number
  lcp_p75: number | null
  cls_p75: number | null
  inp_p75: number | null
}

interface RumSummary {
  window_days: number
  sample_count: number
  metrics: RumMetricSummary[]
  pages: RumPageSummary[]
}

const tabs = computed<TabItem[]>(() => [
  { label: t('administration.tabs.system'), value: 'system' },
  { label: t('administration.tabs.activity'), value: 'activity' },
  { label: t('administration.tabs.users'), value: 'users' },
  { label: t('administration.tabs.backup'), value: 'backup' },
  { label: t('administration.tabs.branding'), value: 'branding', icon: Palette },
])

const { current, setTab } = useTabQuery(
  ['system', 'activity', 'users', 'backup', 'branding'],
  'system',
)

const baseURL = adminApiUrl
const ACTIVITY_LOG_PAGE_SIZE = 3

/* ── System health ────────────────────────────────────────────────────── */

const healthMetrics = ref<HealthMetrics>({
  cpu_usage: 0,
  memory_usage: 0,
  disk_usage: 0,
  disk_space: 0,
  response_time: 0,
  timestamp: '',
})
const healthLoading = ref(false)
const healthError = ref(false)

const percentValue = (value: number) =>
  t('administration.health.values.percent', { value: value ?? 0 })

const healthRows = computed(() => [
  {
    label: t('administration.health.labels.cpu'),
    icon: Cpu,
    value: percentValue(healthMetrics.value.cpu_usage),
    percent: healthMetrics.value.cpu_usage ?? 0,
    danger: healthMetrics.value.cpu_usage > 80,
  },
  {
    label: t('administration.health.labels.memory'),
    icon: MemoryStick,
    value: percentValue(healthMetrics.value.memory_usage),
    percent: healthMetrics.value.memory_usage ?? 0,
    danger: healthMetrics.value.memory_usage > 85,
  },
  {
    label: t('administration.health.labels.diskUsage'),
    icon: HardDrive,
    value: percentValue(healthMetrics.value.disk_usage),
    percent: healthMetrics.value.disk_usage ?? 0,
    danger: healthMetrics.value.disk_usage > 90,
  },
  {
    label: t('administration.health.labels.diskSpace'),
    icon: Database,
    value: t('administration.health.values.diskSpace', {
      value: healthMetrics.value.disk_space ?? 0,
    }),
    percent: undefined,
    danger: false,
  },
  {
    label: t('administration.health.labels.responseTime'),
    icon: Timer,
    value: t('administration.health.values.milliseconds', {
      value: healthMetrics.value.response_time ?? 0,
    }),
    percent: undefined,
    danger: healthMetrics.value.response_time > 100,
  },
])

const healthTone = computed<BadgeTone>(() => {
  if (healthLoading.value) return 'info'
  if (healthRows.value.some((row) => row.danger)) return 'warning'
  return healthMetrics.value.timestamp ? 'success' : 'neutral'
})

const healthLabel = computed(() => {
  if (healthLoading.value) return t('administration.health.status.refreshing')
  if (healthRows.value.some((row) => row.danger)) return t('administration.health.status.attention')
  return healthMetrics.value.timestamp
    ? t('administration.health.status.healthy')
    : t('administration.health.status.noData')
})

const fetchHealthMetrics = async () => {
  healthLoading.value = true
  healthError.value = false
  try {
    const { data } = await axios.get(`${baseURL}/health-metrics/current/`)
    if (data) healthMetrics.value = data
  } catch (error) {
    console.error('Failed to fetch health metrics:', error)
    healthError.value = true
  } finally {
    healthLoading.value = false
  }
}

/* ── Web vitals ───────────────────────────────────────────────────────── */

const RUM_THRESHOLDS: Record<string, [number, number]> = {
  LCP: [2500, 4000],
  CLS: [0.1, 0.25],
  INP: [200, 500],
  FCP: [1800, 3000],
  TTFB: [800, 1800],
}
const RUM_CARD_METRICS = ['LCP', 'CLS', 'INP']

const rumSummary = ref<RumSummary>({
  window_days: 7,
  sample_count: 0,
  metrics: [],
  pages: [],
})
const rumLoading = ref(false)

const formatVital = (name: string, value: number | null | undefined) => {
  if (value === null || value === undefined) return '—'
  return name === 'CLS'
    ? value.toFixed(3)
    : t('administration.rum.milliseconds', { value: Math.round(value) })
}

const rumRating = (name: string, value: number) => {
  const [good, poor] = RUM_THRESHOLDS[name] ?? [0, 0]
  if (value <= good) return 'text-success'
  if (value <= poor) return 'text-warning'
  return 'text-danger'
}

const rumCards = computed(() =>
  RUM_CARD_METRICS.map((name) => {
    const metric = rumSummary.value.metrics.find((item) => item.name === name)
    return {
      name,
      value: metric && metric.count ? formatVital(name, metric.p75) : '—',
      color: metric && metric.count ? rumRating(name, metric.p75) : 'text-fg-subtle',
    }
  }),
)

const fetchRumSummary = async () => {
  rumLoading.value = true
  try {
    const { data } = await axios.get(`${baseURL}/rum/summary/?days=7`)
    if (data) rumSummary.value = data
  } catch (error) {
    console.error('Failed to load RUM summary:', error)
    toast.error(
      t('administration.rum.loadFailed'),
      t('administration.rum.loadFailedHint'),
    )
  } finally {
    rumLoading.value = false
  }
}

/* ── Activity log ─────────────────────────────────────────────────────── */

const activityLogs = ref<ActivityLog[]>([])
const logsLoading = ref(false)
const logsError = ref(false)
const logsTotal = ref(0)
const currentPage = ref(1)
const totalPages = ref(1)
const logFilter = ref('all')
const logSearch = ref('')

let searchTimer: ReturnType<typeof setTimeout> | undefined
const onSearchInput = () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => fetchActivityLogs(1), 300)
}

onBeforeUnmount(() => {
  if (searchTimer) clearTimeout(searchTimer)
})

const hasLogFilters = computed(() => logSearch.value.trim() !== '' || logFilter.value !== 'all')

const clearLogFilters = () => {
  logSearch.value = ''
  logFilter.value = 'all'
  fetchActivityLogs(1)
}

const actionTone = (action: string): BadgeTone => {
  switch ((action || '').toLowerCase()) {
    case 'login':
      return 'info'
    case 'create':
      return 'success'
    case 'delete':
      return 'danger'
    case 'update':
      return 'warning'
    default:
      return 'neutral'
  }
}

const fetchActivityLogs = async (page = 1) => {
  logsLoading.value = true
  logsError.value = false
  try {
    const params: Record<string, string | number> = {
      page,
      page_size: ACTIVITY_LOG_PAGE_SIZE,
    }
    if (logFilter.value !== 'all') params.action = logFilter.value
    if (logSearch.value.trim()) params.search = logSearch.value.trim()

    const { data } = await axios.get(`${baseURL}/activity-logs/`, { params })

    activityLogs.value = Array.isArray(data) ? data : data?.results || []
    logsTotal.value = Array.isArray(data) ? data.length : (data?.count ?? activityLogs.value.length)
    currentPage.value = page
    totalPages.value = Array.isArray(data)
      ? 1
      : Math.max(1, Math.ceil((data?.count ?? 0) / ACTIVITY_LOG_PAGE_SIZE))
  } catch (error) {
    console.error('Failed to fetch activity logs:', error)
    logsError.value = true
    activityLogs.value = []
  } finally {
    logsLoading.value = false
  }
}

/* ── Users ────────────────────────────────────────────────────────────── */

const users = ref<User[]>([])
const usersLoading = ref(false)
const usersError = ref(false)

const userSearch = ref('')
const userRoleFilter = ref('all')

const userRoles = computed(() =>
  Array.from(new Set(users.value.map((user) => user.role).filter(Boolean))).sort(),
)

const hasUserFilters = computed(
  () => userSearch.value.trim() !== '' || userRoleFilter.value !== 'all',
)

const filteredUsers = computed(() => {
  const query = userSearch.value.trim().toLowerCase()

  return users.value.filter((user) => {
    if (userRoleFilter.value !== 'all' && user.role !== userRoleFilter.value) return false
    if (!query) return true
    return [user.full_name, user.email, user.department, user.role].some((value) =>
      (value ?? '').toLowerCase().includes(query),
    )
  })
})

const clearUserFilters = () => {
  userSearch.value = ''
  userRoleFilter.value = 'all'
}

const fetchUsers = async () => {
  usersLoading.value = true
  usersError.value = false
  try {
    const { data } = await axios.get(`${baseURL}/users/`)
    users.value = Array.isArray(data) ? data : data?.results || []
  } catch (error) {
    console.error('Failed to fetch users:', error)
    usersError.value = true
  } finally {
    usersLoading.value = false
  }
}

/* ── User form ────────────────────────────────────────────────────────── */

const roleOptions = computed(() =>
  [
    'admin',
    'production_planner',
    'production_manager',
    'quality_control_manager',
    'quality_control_inspector',
    'supervisor',
    'operator',
  ].map((value) => ({ value, label: roleLabel(value) })),
)

const ROLE_KEY_BY_LABEL: Record<string, string> = {
  Admin: 'admin',
  'Production Planner': 'production_planner',
  'Production Manager': 'production_manager',
  'Quality Control Manager': 'quality_control_manager',
  'Quality Control Inspector': 'quality_control_inspector',
  Supervisor: 'supervisor',
  Operator: 'operator',
}

const showUserCrtPopup = ref(false)
const editingUserId = ref<number | null>(null)
const savingUser = ref(false)
const showPassword = ref(false)
const userErrors = ref<Record<string, string>>({})

const emptyUserForm = () => ({
  full_name: '',
  email: '',
  contact_number: '',
  department: '',
  account_status: true,
  role: 'operator',
  password: '',
})

const userForm = reactive(emptyUserForm())

const resetUserForm = () => {
  Object.assign(userForm, emptyUserForm())
  editingUserId.value = null
  showPassword.value = false
  userErrors.value = {}
}

const openCreateUserPopup = () => {
  resetUserForm()
  showUserCrtPopup.value = true
}

const openEditUserPopup = (user: User) => {
  Object.assign(userForm, {
    full_name: user.full_name ?? '',
    email: user.email ?? '',
    contact_number: user.contact_number ?? '',
    department: user.department ?? '',
    account_status: Boolean(user.account_status),
    role: ROLE_KEY_BY_LABEL[user.role] ?? user.role,
    password: '',
  })
  editingUserId.value = user.id
  showPassword.value = false
  userErrors.value = {}
  showUserCrtPopup.value = true
}

const closeUserForm = () => {
  showUserCrtPopup.value = false
  savingUser.value = false
}

const clearUserError = (field: string) => {
  const next = { ...userErrors.value }
  delete next[field]
  userErrors.value = next
}

const validateUserForm = () => {
  const errors: Record<string, string> = {}
  if (!userForm.full_name.trim()) {
    errors.full_name = t('administration.userForm.errors.fullName')
  }
  if (!userForm.email.trim()) {
    errors.email = t('administration.userForm.errors.email')
  } else if (!/^[^\s@]+@[^\s@]+\.[A-Za-z]{2,}$/.test(userForm.email.trim())) {
    errors.email = t('administration.userForm.errors.emailInvalid')
  }
  if (!userForm.role) errors.role = t('administration.userForm.errors.role')
  if (!editingUserId.value && !userForm.password) {
    errors.password = t('administration.userForm.errors.password')
  } else if (userForm.password && userForm.password.length < 8) {
    errors.password = t('administration.userForm.errors.passwordLength')
  }
  return errors
}

const submitUserForm = async () => {
  if (savingUser.value) return

  const errors = validateUserForm()
  userErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error(t('validation.fixErrors'), t('validation.required'))
    return
  }

  const payload: Record<string, unknown> = {
    full_name: userForm.full_name.trim(),
    email: userForm.email.trim(),
    contact_number: userForm.contact_number.trim(),
    department: userForm.department.trim(),
    account_status: userForm.account_status,
    role: userForm.role,
  }
  // The API rejects a blank password on update, so only send it when set.
  if (!editingUserId.value || userForm.password) {
    payload.password = userForm.password
  }

  savingUser.value = true
  try {
    if (editingUserId.value) {
      await axios.patch(`${baseURL}/users/${editingUserId.value}/`, payload)
    } else {
      await axios.post(`${baseURL}/users/`, payload)
    }
    await fetchUsers()
    toast.success(
      editingUserId.value
        ? t('administration.userForm.toasts.updated')
        : t('administration.userForm.toasts.created'),
      userForm.full_name.trim() || userForm.email.trim(),
    )
    showUserCrtPopup.value = false
    resetUserForm()
  } catch (error: any) {
    console.error('Failed to save user:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      const mapped: Record<string, string> = {}
      for (const [field, value] of Object.entries(data)) {
        mapped[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
      userErrors.value = mapped
    }
    toast.error(
      t('administration.userForm.errors.saveFailed'),
      t('validation.fixErrors'),
    )
  } finally {
    savingUser.value = false
  }
}

const deleteUser = async (user: User) => {
  const confirmed = await confirmAction({
    title: t('administration.userForm.toasts.deleteTitle'),
    message: t('administration.userForm.toasts.deleteMessage', {
      name: user.full_name || user.email,
    }),
    confirmLabel: t('administration.userForm.toasts.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${baseURL}/users/${user.id}/`)
    await fetchUsers()
    toast.success(
      t('administration.userForm.toasts.deleted'),
      user.full_name || user.email,
    )
  } catch (error) {
    console.error('Failed to delete user:', error)
    toast.error(
      t('administration.userForm.toasts.deleteFailed'),
      t('administration.userForm.toasts.nothingChanged'),
    )
  }
}

/* ── Backups ──────────────────────────────────────────────────────────── */

const backups = ref<Backup[]>([])
const backupLoading = ref(false)
const backupError = ref('')

const fetchBackups = async () => {
  backupLoading.value = true
  backupError.value = ''
  try {
    const { data } = await axios.get(`${baseURL}/backups/`)
    backups.value = Array.isArray(data) ? data : data?.results || []
  } catch (error) {
    console.error('Failed to fetch backups:', error)
    backupError.value = t('administration.backup.loadFailed')
  } finally {
    backupLoading.value = false
  }
}

const waitForJob = async (jobId: number, attempts = 40) => {
  for (let attempt = 0; attempt < attempts; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 1500))
    const { data } = await axios.get(`${baseURL}/jobs/${jobId}/`)
    if (data?.status === 'succeeded' || data?.status === 'failed') return data
  }
  throw new Error(t('administration.backup.toasts.stillRunning'))
}

const createBackup = async () => {
  if (backupLoading.value) return
  backupLoading.value = true
  backupError.value = ''
  try {
    const { data } = await axios.post(`${baseURL}/backups/enqueue_backup/`)
    if (!data?.id) throw new Error(t('administration.backup.toasts.noJobId'))

    let job = data
    if (job.status !== 'succeeded' && job.status !== 'failed') {
      job = await waitForJob(job.id)
    }

    if (job.status === 'succeeded') {
      await fetchBackups()
      toast.success(
        t('administration.backup.toasts.created'),
        job.result?.file_path ||
          job.result?.filename ||
          t('administration.backup.toasts.createdHint'),
      )
    } else {
      toast.error(
        t('administration.backup.toasts.failed'),
        job.error || t('administration.backup.toasts.failedHint'),
      )
    }
  } catch (error) {
    console.error('Backup creation failed:', error)
    backupError.value = t('administration.backup.loadFailed')
    toast.error(
      t('administration.backup.toasts.createFailed'),
      t('administration.backup.toasts.createFailedHint'),
    )
  } finally {
    backupLoading.value = false
  }
}

const downloadBackup = async (backupId: number) => {
  backupLoading.value = true
  try {
    const { data } = await axios.get(`${baseURL}/backups/${backupId}/download/`, {
      responseType: 'blob',
    })

    if (data) {
      const url = window.URL.createObjectURL(new Blob([data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `fpms_backup_${backupId}.sql`)
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      toast.success(
        t('administration.backup.downloadStarted'),
        `fpms_backup_${backupId}.sql`,
      )
    }
  } catch (error) {
    console.error('Download failed:', error)
    toast.error(
      t('administration.backup.downloadFailed'),
      t('administration.backup.toasts.tryAgain'),
    )
  } finally {
    backupLoading.value = false
  }
}

const restoreBackup = async (backupId: number) => {
  const confirmed = await confirmAction({
    title: t('administration.backup.toasts.restoreTitle'),
    message: t('administration.backup.toasts.restoreMessage'),
    confirmLabel: t('administration.backup.toasts.restoreConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  backupLoading.value = true
  try {
    const { data } = await axios.post(`${baseURL}/backups/${backupId}/restore/`)
    if (data?.status === 'success') {
      toast.success(
        t('administration.backup.toasts.restored'),
        t('administration.backup.toasts.restoredHint', { id: backupId }),
      )
    } else {
      toast.error(
        t('administration.backup.toasts.restoreIncomplete'),
        t('administration.backup.toasts.restoreIncompleteHint'),
      )
    }
  } catch (error) {
    console.error('Restore failed:', error)
    toast.error(
      t('administration.backup.toasts.restoreFailed'),
      t('administration.backup.toasts.restoreFailedHint'),
    )
  } finally {
    backupLoading.value = false
  }
}

/* ── Formatting ───────────────────────────────────────────────────────── */

onMounted(() => {
  fetchUsers()
  fetchActivityLogs()
  fetchBackups()
  fetchHealthMetrics()
  fetchRumSummary()
})
</script>
