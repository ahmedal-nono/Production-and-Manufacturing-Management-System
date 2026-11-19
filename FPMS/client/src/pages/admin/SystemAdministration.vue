<template>
  <div>
    <PageHeader
      eyebrow="System"
      title="Administration"
      description="Monitor system health, audit user activity, manage accounts and back up data."
    >
      <template #actions>
        <Button variant="secondary" size="sm" :loading="healthLoading" @click="fetchHealthMetrics">
          <template #icon><RefreshCw class="size-4" aria-hidden="true" /></template>
          Refresh health
        </Button>
      </template>
    </PageHeader>

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4">
      <!-- ─── System health ───────────────────────────────────────────── -->
      <div v-if="current === 'system'" class="grid gap-4 lg:grid-cols-2">
        <Card title="System performance" subtitle="Live metrics from the application host">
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
              <span>Failed to load host metrics.</span>
            </p>
            <Button variant="secondary" size="sm" @click="fetchHealthMetrics">Retry</Button>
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
                  :aria-label="`${metric.label}: ${metric.percent} percent`"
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
              Last updated: {{ formatDateTime(healthMetrics.timestamp) }}
            </p>
          </template>
        </Card>

        <Card title="Web vitals" :subtitle="`Browser samples · last ${rumSummary.window_days} days`">
          <template #actions>
            <Button variant="ghost" size="sm" :loading="rumLoading" @click="fetchRumSummary">
              Refresh
            </Button>
          </template>

          <p v-if="!rumSummary.sample_count" class="py-6 text-center text-sm text-fg-muted">
            No browser samples yet.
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
                <p class="text-xs text-fg-subtle">Samples</p>
                <p class="tabular mt-1 text-sm font-semibold text-fg">
                  {{ rumSummary.sample_count }}
                </p>
              </div>
            </div>

            <details v-if="rumSummary.pages.length" class="mt-4">
              <summary
                class="cursor-pointer rounded-control text-sm font-medium text-fg-muted hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              >
                Top pages (p75)
              </summary>
              <div class="mt-2 hidden overflow-x-auto rounded-card border border-line 2xl:block">
                <table class="w-full text-left text-sm">
                  <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                    <tr>
                      <th scope="col" class="px-3 py-2 font-semibold">Page</th>
                      <th scope="col" class="px-3 py-2 font-semibold">LCP</th>
                      <th scope="col" class="px-3 py-2 font-semibold">CLS</th>
                      <th scope="col" class="px-3 py-2 font-semibold">INP</th>
                      <th scope="col" class="px-3 py-2 text-right font-semibold">Count</th>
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
                      <td class="px-3 py-2 text-right text-fg-muted tabular-nums">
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
                    <div class="text-right">
                      <dt class="text-fg-subtle">Count</dt>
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
              <label for="activity-search" class="sr-only">Search activity log</label>
              <Search
                class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="activity-search"
                v-model="logSearch"
                type="search"
                placeholder="Search user, email or action"
                :class="searchControlClasses"
                @input="onSearchInput"
              />
            </div>

            <div class="w-full sm:w-40">
              <label for="activity-action" class="sr-only">Filter by action</label>
              <select
                id="activity-action"
                v-model="logFilter"
                :class="controlClasses"
                @change="fetchActivityLogs(1)"
              >
                <option value="all">All actions</option>
                <option value="login">Login</option>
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
            Refresh
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="logsLoading">Loading activity…</template>
            <template v-else-if="logsError">Activity log unavailable</template>
            <template v-else>
              Showing {{ activityLogs.length }} of {{ logsTotal }} records
              <template v-if="totalPages > 1"> · page {{ currentPage }} of {{ totalPages }}</template>
            </template>
          </p>

          <Button
            v-if="hasLogFilters"
            variant="ghost"
            size="sm"
            @click="clearLogFilters"
          >
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            Clear filters
          </Button>
        </div>

        <div
          v-if="logsError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>Failed to load the activity log.</span>
          </p>
          <Button variant="secondary" size="sm" @click="fetchActivityLogs(currentPage)">Retry</Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">User</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Action</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">Email</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    IP address
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">When</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="logsLoading" :rows="3" :cols="5" />
                <tr v-else-if="!activityLogs.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="Activity"
                      :title="hasLogFilters ? 'No matching activity' : 'No activity recorded'"
                      :description="
                        hasLogFilters
                          ? 'Try a different search term or action.'
                          : 'User actions appear here as soon as they are logged.'
                      "
                    >
                      <Button
                        v-if="hasLogFilters"
                        variant="secondary"
                        size="sm"
                        @click="clearLogFilters"
                      >
                        Clear filters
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
                    <p class="font-medium text-fg">{{ activity.user || 'Unknown user' }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle tabular-nums">
                      #{{ activity.id }} · {{ activity.model || 'system' }}
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle lg:hidden">
                      {{ activity.details?.email || 'No email' }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="actionTone(activity.action)" dot class="capitalize">
                      {{ activity.action }}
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
              :title="hasLogFilters ? 'No matching activity' : 'No activity recorded'"
              :description="
                hasLogFilters
                  ? 'Try a different search term or action.'
                  : 'User actions appear here as soon as they are logged.'
              "
            >
              <Button v-if="hasLogFilters" variant="secondary" size="sm" @click="clearLogFilters">
                Clear filters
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
                      {{ activity.user || 'Unknown user' }}
                    </p>
                    <p class="mt-0.5 truncate text-xs text-fg-subtle">
                      {{ activity.details?.email || 'No email' }}
                    </p>
                  </div>
                  <Badge :tone="actionTone(activity.action)" dot class="capitalize">
                    {{ activity.action }}
                  </Badge>
                </div>
                <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <dt class="text-fg-subtle">Record</dt>
                    <dd class="mt-0.5 font-medium text-fg tabular-nums">#{{ activity.id }}</dd>
                  </div>
                  <div>
                    <dt class="text-fg-subtle">Model</dt>
                    <dd class="mt-0.5 font-medium text-fg">{{ activity.model || 'System' }}</dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">IP address</dt>
                    <dd class="mt-0.5 font-mono font-medium text-fg">
                      {{ activity.ip_address || '—' }}
                    </dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">When</dt>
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
              Page {{ currentPage }} of {{ totalPages }}
            </p>
            <div class="grid grid-cols-2 gap-2 sm:flex sm:items-center">
              <Button
                variant="secondary"
                size="sm"
                :disabled="currentPage === 1 || logsLoading"
                @click="fetchActivityLogs(currentPage - 1)"
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                size="sm"
                :disabled="currentPage >= totalPages || logsLoading"
                @click="fetchActivityLogs(currentPage + 1)"
              >
                Next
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
              <label for="user-search" class="sr-only">Search users</label>
              <Search
                class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="user-search"
                v-model="userSearch"
                type="search"
                placeholder="Search name, email or department"
                :class="searchControlClasses"
              />
            </div>

            <div class="w-full sm:w-52">
              <label for="user-role" class="sr-only">Filter by role</label>
              <select id="user-role" v-model="userRoleFilter" :class="controlClasses">
                <option value="all">All roles</option>
                <option v-for="role in userRoles" :key="role" :value="role">{{ role }}</option>
              </select>
            </div>
          </div>

          <Button class="w-full shrink-0 sm:w-auto" @click="openCreateUserPopup">
            <template #icon><UserPlus class="size-4" aria-hidden="true" /></template>
            Create user
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="usersLoading">Loading users…</template>
            <template v-else-if="usersError">User accounts unavailable</template>
            <template v-else>
              Showing {{ filteredUsers.length }} of {{ users.length }}
              {{ users.length === 1 ? 'user' : 'users' }}
            </template>
          </p>

          <Button v-if="hasUserFilters" variant="ghost" size="sm" @click="clearUserFilters">
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            Clear filters
          </Button>
        </div>

        <div
          v-if="usersError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>Failed to load user accounts.</span>
          </p>
          <Button variant="secondary" size="sm" @click="fetchUsers">Retry</Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Name</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Email</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                    Contact
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    Department
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold sm:table-cell">Role</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
                  <th scope="col" class="px-2 py-2.5 text-right font-semibold xl:px-3">
                    <span class="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="usersLoading" :rows="4" :cols="7" />
                <tr v-else-if="!filteredUsers.length">
                  <td colspan="7">
                    <EmptyState
                      :icon="Users"
                      :title="hasUserFilters ? 'No matching users' : 'No user accounts'"
                      :description="
                        hasUserFilters
                          ? 'Try a different search term or role.'
                          : 'Create an account to give a teammate access.'
                      "
                    >
                      <Button
                        v-if="hasUserFilters"
                        variant="secondary"
                        size="sm"
                        @click="clearUserFilters"
                      >
                        Clear filters
                      </Button>
                      <Button v-else size="sm" @click="openCreateUserPopup">Create user</Button>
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
                      {{ user.contact_number || 'No contact' }}
                    </p>
                  </td>
                  <td class="max-w-[16rem] px-3 py-3">
                    <p class="truncate text-fg-muted">{{ user.email }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle xl:hidden">
                      {{ user.department || 'No department' }}
                    </p>
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted 2xl:table-cell">
                    {{ user.contact_number || '—' }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                    {{ user.department || '—' }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap sm:table-cell">
                    <Badge tone="neutral">{{ user.role }}</Badge>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="user.account_status ? 'success' : 'neutral'" dot>
                      {{ user.account_status ? 'Active' : 'Inactive' }}
                    </Badge>
                  </td>
                  <td class="px-2 py-3 xl:px-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="`Edit ${user.full_name}`"
                        size="sm"
                        @click="openEditUserPopup(user)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="`Delete ${user.full_name}`"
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
              :title="hasUserFilters ? 'No matching users' : 'No user accounts'"
              :description="
                hasUserFilters
                  ? 'Try a different search term or role.'
                  : 'Create an account to give a teammate access.'
              "
            >
              <Button v-if="hasUserFilters" variant="secondary" size="sm" @click="clearUserFilters">
                Clear filters
              </Button>
              <Button v-else size="sm" @click="openCreateUserPopup">Create user</Button>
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
                    {{ user.account_status ? 'Active' : 'Inactive' }}
                  </Badge>
                </div>

                <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <dt class="text-fg-subtle">Role</dt>
                    <dd class="mt-0.5 font-medium text-fg">{{ user.role }}</dd>
                  </div>
                  <div>
                    <dt class="text-fg-subtle">Department</dt>
                    <dd class="mt-0.5 font-medium text-fg">{{ user.department || '—' }}</dd>
                  </div>
                  <div class="col-span-2">
                    <dt class="text-fg-subtle">Contact</dt>
                    <dd class="mt-0.5 font-medium text-fg tabular-nums">
                      {{ user.contact_number || '—' }}
                    </dd>
                  </div>
                </dl>

                <div class="mt-3 grid grid-cols-2 gap-2">
                  <Button variant="secondary" @click="openEditUserPopup(user)">Edit</Button>
                  <Button variant="danger" @click="deleteUser(user)">Delete</Button>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <!-- ─── Backup ──────────────────────────────────────────────────── -->
      <div v-else class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="backupLoading">Working on backups…</template>
            <template v-else-if="backupError">Backups unavailable</template>
            <template v-else>
              {{ backups.length }} {{ backups.length === 1 ? 'backup' : 'backups' }} available
            </template>
          </p>

          <Button class="w-full shrink-0 sm:w-auto" :loading="backupLoading" @click="createBackup">
            <template #icon><Database class="size-4" aria-hidden="true" /></template>
            Create backup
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
          <Button variant="secondary" size="sm" @click="fetchBackups">Retry</Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Backup</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Created</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">File</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">Status</th>
                  <th scope="col" class="px-3 py-2.5 text-right font-semibold">
                    <span class="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="backupLoading && !backups.length" :rows="3" :cols="5" />
                <tr v-else-if="!backups.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="DatabaseBackup"
                      title="No backups yet"
                      description="Create a snapshot of the database before risky changes."
                    >
                      <Button size="sm" :loading="backupLoading" @click="createBackup">
                        Create backup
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
                      {{ backup.status || 'Ready' }}
                    </Badge>
                  </td>
                  <td class="px-3 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="`Download backup ${backup.id}`"
                        size="sm"
                        @click="downloadBackup(backup.id)"
                      >
                        <Download class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="`Restore backup ${backup.id}`"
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
              title="No backups yet"
              description="Create a snapshot of the database before risky changes."
            >
              <Button size="sm" :loading="backupLoading" @click="createBackup">
                Create backup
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
                    {{ backup.status || 'Ready' }}
                  </Badge>
                </div>
                <p class="mt-2 truncate font-mono text-xs text-fg-muted">
                  fpms_backup_{{ backup.id }}.sql
                </p>
                <div class="mt-3 grid grid-cols-2 gap-2">
                  <Button variant="secondary" @click="downloadBackup(backup.id)">Download</Button>
                  <Button variant="secondary" @click="restoreBackup(backup.id)">Restore</Button>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <!-- Create / edit user -->
    <Popup
      modern
      :title="editingUserId ? 'Edit user' : 'Create user'"
      size="md"
      :visible="showUserCrtPopup"
      @update:visible="closeUserForm"
    >
      <form id="user-form" class="space-y-4" novalidate @submit.prevent="submitUserForm">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Full name" html-for="user-full-name" required :error="userErrors.full_name">
            <input
              id="user-full-name"
              v-model="userForm.full_name"
              type="text"
              maxlength="150"
              placeholder="Jane Cooper"
              :class="controlClasses"
              :aria-invalid="userErrors.full_name ? true : undefined"
              @input="clearUserError('full_name')"
            />
          </Field>

          <Field label="Email" html-for="user-email" required :error="userErrors.email">
            <input
              id="user-email"
              v-model="userForm.email"
              type="email"
              maxlength="254"
              placeholder="jane@company.com"
              :class="controlClasses"
              :aria-invalid="userErrors.email ? true : undefined"
              @input="clearUserError('email')"
            />
          </Field>

          <Field label="Contact number" html-for="user-contact" :error="userErrors.contact_number">
            <input
              id="user-contact"
              v-model="userForm.contact_number"
              type="tel"
              inputmode="tel"
              maxlength="32"
              placeholder="+1 555 0100"
              :class="controlClasses"
              :aria-invalid="userErrors.contact_number ? true : undefined"
              @input="clearUserError('contact_number')"
            />
          </Field>

          <Field label="Department" html-for="user-department" :error="userErrors.department">
            <input
              id="user-department"
              v-model="userForm.department"
              type="text"
              maxlength="120"
              placeholder="Production"
              :class="controlClasses"
              :aria-invalid="userErrors.department ? true : undefined"
              @input="clearUserError('department')"
            />
          </Field>

          <Field label="Role" html-for="user-role-field" required :error="userErrors.role">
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

          <Field label="Status" html-for="user-status" required>
            <select id="user-status" v-model="userForm.account_status" :class="controlClasses">
              <option :value="true">Active</option>
              <option :value="false">Inactive</option>
            </select>
          </Field>
        </div>

        <Field
          :label="editingUserId ? 'New password' : 'Password'"
          html-for="user-password"
          :required="!editingUserId"
          :hint="editingUserId ? 'Leave blank to keep the current password.' : undefined"
          :error="userErrors.password"
        >
          <div class="relative">
            <input
              id="user-password"
              v-model="userForm.password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="new-password"
              placeholder="At least 8 characters"
              :class="[controlClasses, 'pr-12']"
              :aria-invalid="userErrors.password ? true : undefined"
              @input="clearUserError('password')"
            />
            <IconButton
              :label="showPassword ? 'Hide password' : 'Show password'"
              class="absolute top-1/2 right-1 -translate-y-1/2"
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
          <Button variant="secondary" :disabled="savingUser" @click="closeUserForm">Cancel</Button>
          <Button type="submit" form="user-form" :loading="savingUser">
            {{ editingUserId ? 'Save changes' : 'Create user' }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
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
import type { TabItem } from '@/ui/tabs'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface User {
  id: number
  full_name: string
  email: string
  contact_number: string
  department: string
  role: string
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

const tabs: TabItem[] = [
  { label: 'System health', value: 'system' },
  { label: 'Activity log', value: 'activity' },
  { label: 'Users', value: 'users' },
  { label: 'Backup', value: 'backup' },
]

const { current, setTab } = useTabQuery(
  tabs.map((tab) => tab.value!),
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

const healthRows = computed(() => [
  {
    label: 'CPU usage',
    icon: Cpu,
    value: `${healthMetrics.value.cpu_usage ?? 0}%`,
    percent: healthMetrics.value.cpu_usage ?? 0,
    danger: healthMetrics.value.cpu_usage > 80,
  },
  {
    label: 'Memory usage',
    icon: MemoryStick,
    value: `${healthMetrics.value.memory_usage ?? 0}%`,
    percent: healthMetrics.value.memory_usage ?? 0,
    danger: healthMetrics.value.memory_usage > 85,
  },
  {
    label: 'Disk usage',
    icon: HardDrive,
    value: `${healthMetrics.value.disk_usage ?? 0}%`,
    percent: healthMetrics.value.disk_usage ?? 0,
    danger: healthMetrics.value.disk_usage > 90,
  },
  {
    label: 'Disk space',
    icon: Database,
    value: `${healthMetrics.value.disk_space ?? 0} GB available`,
    percent: undefined,
    danger: false,
  },
  {
    label: 'Response time',
    icon: Timer,
    value: `${healthMetrics.value.response_time ?? 0} ms`,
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
  if (healthLoading.value) return 'Refreshing'
  if (healthRows.value.some((row) => row.danger)) return 'Needs attention'
  return healthMetrics.value.timestamp ? 'Healthy' : 'No data'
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
  return name === 'CLS' ? value.toFixed(3) : `${Math.round(value)} ms`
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
    toast.error('Could not load web vitals', 'The browser sample summary is unavailable.')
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

const roleOptions = [
  { value: 'admin', label: 'Admin' },
  { value: 'production_planner', label: 'Production Planner' },
  { value: 'production_manager', label: 'Production Manager' },
  { value: 'quality_control_manager', label: 'Quality Control Manager' },
  { value: 'quality_control_inspector', label: 'Quality Control Inspector' },
  { value: 'supervisor', label: 'Supervisor' },
  { value: 'operator', label: 'Operator' },
]

const ROLE_KEY_BY_LABEL: Record<string, string> = Object.fromEntries(
  roleOptions.map((option) => [option.label, option.value]),
)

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
  if (!userForm.full_name.trim()) errors.full_name = 'A full name is required'
  if (!userForm.email.trim()) errors.email = 'An email is required'
  else if (!/^[^\s@]+@[^\s@]+\.[A-Za-z]{2,}$/.test(userForm.email.trim())) {
    errors.email = 'Enter a valid email address'
  }
  if (!userForm.role) errors.role = 'A role is required'
  if (!editingUserId.value && !userForm.password) errors.password = 'A password is required'
  else if (userForm.password && userForm.password.length < 8) {
    errors.password = 'Use at least 8 characters'
  }
  return errors
}

const submitUserForm = async () => {
  if (savingUser.value) return

  const errors = validateUserForm()
  userErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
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
      editingUserId.value ? 'User updated' : 'User created',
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
    toast.error('Could not save the user', 'Please check the highlighted fields.')
  } finally {
    savingUser.value = false
  }
}

const deleteUser = async (user: User) => {
  const confirmed = await confirmAction({
    title: 'Delete user?',
    message: `${user.full_name || user.email} will lose access immediately. This cannot be undone.`,
    confirmLabel: 'Delete user',
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${baseURL}/users/${user.id}/`)
    await fetchUsers()
    toast.success('User deleted', user.full_name || user.email)
  } catch (error) {
    console.error('Failed to delete user:', error)
    toast.error('Could not delete the user', 'Nothing was changed — please try again.')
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
    backupError.value = 'Failed to load backups.'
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
  throw new Error('Backup is still running. Start `manage.py run_worker` and try again.')
}

const createBackup = async () => {
  if (backupLoading.value) return
  backupLoading.value = true
  backupError.value = ''
  try {
    const { data } = await axios.post(`${baseURL}/backups/enqueue_backup/`)
    if (!data?.id) throw new Error('The server did not return a job id.')

    let job = data
    if (job.status !== 'succeeded' && job.status !== 'failed') {
      job = await waitForJob(job.id)
    }

    if (job.status === 'succeeded') {
      await fetchBackups()
      toast.success(
        'Backup created',
        job.result?.file_path || job.result?.filename || 'The snapshot is ready to download.',
      )
    } else {
      toast.error('Backup failed', job.error || 'The backup job did not complete.')
    }
  } catch (error) {
    console.error('Backup creation failed:', error)
    backupError.value = 'Failed to create the backup. Please try again.'
    toast.error('Could not create the backup', 'Please check the server logs and retry.')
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
      toast.success('Download started', `fpms_backup_${backupId}.sql`)
    }
  } catch (error) {
    console.error('Download failed:', error)
    toast.error('Could not download the backup', 'Please try again.')
  } finally {
    backupLoading.value = false
  }
}

const restoreBackup = async (backupId: number) => {
  const confirmed = await confirmAction({
    title: 'Restore this backup?',
    message:
      'Current data will be overwritten with the contents of the selected snapshot. This cannot be undone.',
    confirmLabel: 'Restore database',
    tone: 'danger',
  })
  if (!confirmed) return

  backupLoading.value = true
  try {
    const { data } = await axios.post(`${baseURL}/backups/${backupId}/restore/`)
    if (data?.status === 'success') {
      toast.success('Database restored', `Backup #${backupId} has been applied.`)
    } else {
      toast.error('Restore did not complete', 'Check the server logs for details.')
    }
  } catch (error) {
    console.error('Restore failed:', error)
    toast.error('Could not restore the backup', 'Please check the server logs and retry.')
  } finally {
    backupLoading.value = false
  }
}

/* ── Formatting ───────────────────────────────────────────────────────── */

const dateTimeFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

const formatDateTime = (value: string) => {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '—' : dateTimeFormatter.format(date)
}

onMounted(() => {
  fetchUsers()
  fetchActivityLogs()
  fetchBackups()
  fetchHealthMetrics()
  fetchRumSummary()
})
</script>
