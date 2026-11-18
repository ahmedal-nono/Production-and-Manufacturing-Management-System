<template>
  <div>
    <PageHeader
      eyebrow="Operations"
      title="Workcenters"
      description="Manage workcenters and workstations, watch live performance and schedule maintenance."
    />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <!-- ─── Workcenters ─────────────────────────────────────────────── -->
      <div v-if="current === 'workcenters'">
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div class="relative w-full sm:w-72">
              <label for="workcenter-search" class="sr-only">Search workcenters</label>
              <Search
                class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="workcenter-search"
                v-model="workcenterSearch"
                type="search"
                placeholder="Search name, code or location"
                :class="searchControlClasses"
              />
            </div>

            <div class="w-full sm:w-44">
              <label for="workcenter-status" class="sr-only">Filter by status</label>
              <select id="workcenter-status" v-model="workcenterStatus" :class="controlClasses">
                <option value="all">All statuses</option>
                <option v-for="status in workcenterStatuses" :key="status" :value="status">
                  {{ status }}
                </option>
              </select>
            </div>
          </div>

          <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openCreateWorkCenter">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            New workcenter
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="workCentersLoading">Loading workcenters…</template>
            <template v-else>
              Showing {{ filteredWorkCenters.length }} of {{ workCenters.length }}
              {{ workCenters.length === 1 ? 'workcenter' : 'workcenters' }}
              <template v-if="workCenters.length"> · {{ workstations.length }} workstations</template>
            </template>
          </p>

          <Button v-if="hasWorkcenterFilters" variant="ghost" size="sm" @click="clearWorkcenterFilters">
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            Clear filters
          </Button>
        </div>

        <div
          v-if="workCentersError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>Failed to load workcenters.</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchWorkCenters">Retry</Button>
        </div>

        <div v-else-if="workCentersLoading" class="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
            aria-hidden="true"
          >
            <div class="h-4 w-1/3 rounded bg-line" />
            <div class="mt-2 h-3 w-2/3 rounded bg-line" />
            <div class="mt-4 h-3 w-1/2 rounded bg-line" />
          </div>
        </div>

        <EmptyState
          v-else-if="!filteredWorkCenters.length"
          class="mt-3"
          :icon="Building2"
          :title="hasWorkcenterFilters ? 'No matching workcenters' : 'No workcenters yet'"
          :description="
            hasWorkcenterFilters
              ? 'Try a different search term or status.'
              : 'Workcenters group the workstations that share a location and production role.'
          "
        >
          <Button v-if="hasWorkcenterFilters" variant="secondary" size="sm" @click="clearWorkcenterFilters">
            Clear filters
          </Button>
          <Button v-else-if="canManage" size="sm" @click="openCreateWorkCenter">
            New workcenter
          </Button>
        </EmptyState>

        <ul v-else class="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <li v-for="center in filteredWorkCenters" :key="center.id">
            <button
              type="button"
              class="flex h-full w-full cursor-pointer flex-col rounded-card border border-line bg-surface p-4 text-left transition-colors hover:border-line-strong hover:bg-surface-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              @click="openWorkCenterDetails(center)"
            >
              <div class="flex w-full items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="truncate font-semibold text-fg">{{ center.name }}</p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    {{ center.location || 'No location' }}
                  </p>
                </div>
                <Badge :tone="statusTone(center.status)">{{ center.status || 'Inactive' }}</Badge>
              </div>

              <p class="mt-3 line-clamp-2 text-sm text-fg-muted">
                {{ center.remarks || 'No remarks recorded.' }}
              </p>

              <div class="mt-auto flex w-full flex-wrap items-center gap-2 pt-3 text-xs text-fg-subtle">
                <span v-if="center.code" class="rounded-full bg-surface-muted px-2 py-0.5 tabular-nums">
                  {{ center.code }}
                </span>
                <span class="inline-flex items-center gap-1">
                  <Wrench class="size-3.5" aria-hidden="true" />
                  {{ stationCount(center.id) }}
                  {{ stationCount(center.id) === 1 ? 'workstation' : 'workstations' }}
                </span>
                <span class="ml-auto inline-flex items-center gap-1 text-accent">
                  Open
                  <ChevronRight class="size-3.5" aria-hidden="true" />
                </span>
              </div>
            </button>
          </li>
        </ul>
      </div>

      <!-- ─── Performance ─────────────────────────────────────────────── -->
      <div v-else-if="current === 'performance'">
        <div class="mb-3 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div class="w-full sm:w-64">
            <Field label="Workcenter" html-for="performance-center">
              <select
                id="performance-center"
                v-model="selectedCenterName"
                :class="controlClasses"
              >
                <option value="">All workcenters</option>
                <option v-for="name in workCenterNames" :key="name" :value="name">{{ name }}</option>
              </select>
            </Field>
          </div>

          <p class="text-xs text-fg-subtle sm:text-right">
            Live snapshot · updated on load
          </p>
        </div>

        <div class="grid gap-3 sm:grid-cols-3">
          <StatCard
            label="Efficiency"
            value="85%"
            hint="Target 80%"
            tone="success"
            :icon="Gauge"
          />
          <StatCard label="Downtime" value="1h 15m" hint="Today" tone="accent" :icon="Timer" />
          <StatCard
            label="Task progress"
            value="65%"
            hint="Current shift"
            tone="info"
            :icon="ChartColumn"
          />
        </div>

        <div class="mt-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div class="relative w-full sm:w-72">
            <label for="station-search" class="sr-only">
              Filter workstation availability
            </label>
            <Search
              class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="station-search"
              v-model="stationSearch"
              type="search"
              placeholder="Filter by workstation or location"
              :class="searchControlClasses"
            />
          </div>
          <p class="text-xs text-fg-subtle" aria-live="polite">
            Showing {{ filteredStations.length }} of {{ workstations.length }} workstations
          </p>
        </div>

        <div
          v-if="workstationsError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>Failed to load workstations.</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchWorkstations">Retry</Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Workstation</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
                  <th scope="col" class="px-3 py-2.5 text-right font-semibold">Capacity</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                    Workcenter
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    Description
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="workstationsLoading" :rows="4" :cols="5" />
                <tr v-else-if="!filteredStations.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="Wrench"
                      :title="stationSearch ? 'No matching workstations' : 'No workstations'"
                      :description="
                        stationSearch
                          ? 'Try a different workstation name or workcenter.'
                          : 'Workstations are added from a workcenter.'
                      "
                    />
                  </td>
                </tr>
                <tr
                  v-for="station in filteredStations"
                  v-else
                  :key="station.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">{{ station.name }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle lg:hidden">
                      {{ centerName(station.work_center) }}
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle xl:hidden">
                      {{ station.description || 'No description' }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(station.status)" dot>{{ station.status }}</Badge>
                  </td>
                  <td class="px-3 py-3 text-right text-fg-muted tabular-nums">
                    {{ station.capacity }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                    {{ centerName(station.work_center) }}
                  </td>
                  <td class="hidden max-w-[20rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">{{ station.description || '—' }}</p>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <ul v-if="!workstationsLoading && filteredStations.length" class="grid gap-3 md:hidden">
            <li
              v-for="station in filteredStations"
              :key="station.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="truncate text-sm font-semibold text-fg">{{ station.name }}</p>
                  <p class="mt-0.5 text-xs text-fg-subtle">{{ centerName(station.work_center) }}</p>
                </div>
                <Badge :tone="statusTone(station.status)" dot>{{ station.status }}</Badge>
              </div>
              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">Capacity</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ station.capacity }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">Description</dt>
                  <dd class="mt-0.5 line-clamp-2 text-fg-muted">
                    {{ station.description || '—' }}
                  </dd>
                </div>
              </dl>
            </li>
          </ul>

          <EmptyState
            v-if="!workstationsLoading && !filteredStations.length"
            class="md:hidden"
            :icon="Wrench"
            :title="stationSearch ? 'No matching workstations' : 'No workstations'"
            description="Workstations are added from a workcenter."
          />
        </div>
      </div>

      <!-- ─── Maintenance ─────────────────────────────────────────────── -->
      <div v-else>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="maintenancesLoading">Loading maintenance…</template>
            <template v-else>
              {{ maintenances.length }} scheduled
              {{ maintenances.length === 1 ? 'task' : 'tasks' }}
            </template>
          </p>

          <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openScheduleMaintenance">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            New maintenance
          </Button>
        </div>

        <div
          v-if="maintenancesError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>Failed to load maintenance tasks.</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchMaintenances">Retry</Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Workstation</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Date</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">Time</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    Recurrence
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Description</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                    Staff notes
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="maintenancesLoading" :rows="4" :cols="6" />
                <tr v-else-if="!maintenances.length">
                  <td colspan="6">
                    <EmptyState
                      :icon="CalendarClock"
                      title="No maintenance scheduled"
                      description="Plan recurring upkeep so workstations stay available."
                    >
                      <Button v-if="canManage" size="sm" @click="openScheduleMaintenance">
                        New maintenance
                      </Button>
                    </EmptyState>
                  </td>
                </tr>
                <tr
                  v-for="main in maintenances"
                  v-else
                  :key="main.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">{{ stationName(main.workstation) }}</p>
                    <p class="mt-0.5 text-xs text-fg-subtle">
                      #{{ main.workstation }} · {{ main.recurrence }}
                    </p>
                  </td>
                  <td class="px-3 py-3 whitespace-nowrap text-fg-muted tabular-nums">
                    {{ formatDate(main.maintenance_date) }}
                    <span class="mt-0.5 block text-xs text-fg-subtle lg:hidden">
                      {{ formatTime(main.maintenance_time) }}
                    </span>
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted tabular-nums lg:table-cell">
                    {{ formatTime(main.maintenance_time) }}
                  </td>
                  <td class="hidden px-3 py-3 xl:table-cell">
                    <Badge :tone="main.recurrence === 'None' ? 'neutral' : 'info'">
                      {{ main.recurrence }}
                    </Badge>
                  </td>
                  <td class="max-w-[20rem] px-3 py-3">
                    <p class="line-clamp-2 text-fg-muted">{{ main.description }}</p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle 2xl:hidden">
                      {{ main.staff_notes || 'No staff notes' }}
                    </p>
                  </td>
                  <td class="hidden max-w-[16rem] px-3 py-3 2xl:table-cell">
                    <p class="truncate text-fg-muted">{{ main.staff_notes || '—' }}</p>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <ul v-if="!maintenancesLoading && maintenances.length" class="grid gap-3 md:hidden">
            <li
              v-for="main in maintenances"
              :key="main.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="truncate text-sm font-semibold text-fg">
                    {{ stationName(main.workstation) }}
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{ formatDate(main.maintenance_date) }} · {{ formatTime(main.maintenance_time) }}
                  </p>
                </div>
                <Badge :tone="main.recurrence === 'None' ? 'neutral' : 'info'">
                  {{ main.recurrence }}
                </Badge>
              </div>
              <p class="mt-3 text-sm text-fg-muted">{{ main.description }}</p>
              <p v-if="main.staff_notes" class="mt-1 text-xs text-fg-subtle">
                Staff: {{ main.staff_notes }}
              </p>
            </li>
          </ul>

          <EmptyState
            v-if="!maintenancesLoading && !maintenances.length"
            class="md:hidden"
            :icon="CalendarClock"
            title="No maintenance scheduled"
            description="Plan recurring upkeep so workstations stay available."
          >
            <Button v-if="canManage" size="sm" @click="openScheduleMaintenance">
              New maintenance
            </Button>
          </EmptyState>
        </div>
      </div>
    </div>

    <!-- Workcenter details -->
    <Popup
      modern
      :title="activeCenter?.name || 'Workcenter'"
      size="xl"
      :visible="showCenterDetails"
      @update:visible="showCenterDetails = $event"
    >
      <div v-if="activeCenter" class="space-y-5">
        <dl class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">Code</dt>
            <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ activeCenter.code || '—' }}</dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">Location</dt>
            <dd class="mt-0.5 font-medium text-fg">{{ activeCenter.location || '—' }}</dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">Status</dt>
            <dd class="mt-1">
              <Badge :tone="statusTone(activeCenter.status)">
                {{ activeCenter.status || 'Inactive' }}
              </Badge>
            </dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">Workstations</dt>
            <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ centerStations.length }}</dd>
          </div>
        </dl>

        <div>
          <p class="text-xs text-fg-subtle">Remarks</p>
          <p class="mt-1 text-sm text-fg-muted">
            {{ activeCenter.remarks || 'No remarks recorded.' }}
          </p>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Workstations in this workcenter</h3>
          <Button v-if="canManage" size="sm" @click="openCreateStation(activeCenter.id)">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            Add workstation
          </Button>
        </div>

        <p v-if="workstationsLoading" class="text-sm text-fg-muted">Loading workstations…</p>

        <div v-else-if="!centerStations.length" class="rounded-card border border-dashed border-line">
          <EmptyState
            :icon="Wrench"
            title="No workstations yet"
            description="Add a workstation to this workcenter to start tracking capacity."
          >
            <Button v-if="canManage" size="sm" @click="openCreateStation(activeCenter.id)">
              Add workstation
            </Button>
          </EmptyState>
        </div>

        <div v-else>
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-left text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Workstation</th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">Status</th>
                  <th scope="col" class="px-3 py-2.5 text-right font-semibold">Capacity</th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    Description
                  </th>
                  <th v-if="canManage" scope="col" class="px-2 py-2.5 text-right font-semibold">
                    <span class="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr
                  v-for="station in centerStations"
                  :key="station.id"
                  class="transition-colors hover:bg-surface-muted/60"
                >
                  <td class="px-3 py-3">
                    <p class="font-medium text-fg">{{ station.name }}</p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle xl:hidden">
                      {{ station.description || 'No description' }}
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(station.status)" dot>{{ station.status }}</Badge>
                  </td>
                  <td class="px-3 py-3 text-right text-fg-muted tabular-nums">
                    {{ station.capacity }}
                  </td>
                  <td class="hidden max-w-[18rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">{{ station.description || '—' }}</p>
                  </td>
                  <td v-if="canManage" class="px-2 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton :label="`View ${station.name}`" size="sm" @click="openViewStation(station)">
                        <Eye class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton :label="`Edit ${station.name}`" size="sm" @click="openEditStation(station)">
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="`Delete ${station.name}`"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="deleteStation(station)"
                      >
                        <Trash2 class="size-4" aria-hidden="true" />
                      </IconButton>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <ul class="grid gap-3 md:hidden">
            <li
              v-for="station in centerStations"
              :key="station.id"
              class="rounded-card border border-line bg-surface p-4"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="truncate text-sm font-semibold text-fg">{{ station.name }}</p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    Capacity {{ station.capacity }} · {{ station.description || 'No description' }}
                  </p>
                </div>
                <Badge :tone="statusTone(station.status)" dot>{{ station.status }}</Badge>
              </div>
              <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
                <Button variant="secondary" size="sm" @click="openViewStation(station)">View</Button>
                <Button variant="secondary" size="sm" @click="openEditStation(station)">Edit</Button>
                <Button variant="danger" size="sm" @click="deleteStation(station)">Delete</Button>
              </div>
            </li>
          </ul>
        </div>
      </div>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showCenterDetails = false">Close</Button>
        </div>
      </template>
    </Popup>

    <!-- Create workcenter -->
    <Popup modern title="New workcenter" size="md" :visible="showCreateWorkCenter" @update:visible="showCreateWorkCenter = $event">
      <form id="workcenter-form" class="space-y-4" novalidate @submit.prevent="createWorkCenter">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Name" html-for="workcenter-name" required :error="workCenterErrors.name">
            <input
              id="workcenter-name"
              v-model="newWorkCenter.name"
              type="text"
              maxlength="255"
              placeholder="Electronics Assembly"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.name ? true : undefined"
              @input="clearWorkCenterError('name')"
            />
          </Field>

          <Field label="Code" html-for="workcenter-code" required :error="workCenterErrors.code">
            <input
              id="workcenter-code"
              v-model="newWorkCenter.code"
              type="text"
              maxlength="255"
              placeholder="WC-ELEC"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.code ? true : undefined"
              @input="clearWorkCenterError('code')"
            />
          </Field>

          <Field label="Location" html-for="workcenter-location" required :error="workCenterErrors.location">
            <input
              id="workcenter-location"
              v-model="newWorkCenter.location"
              type="text"
              maxlength="255"
              placeholder="Hall B"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.location ? true : undefined"
              @input="clearWorkCenterError('location')"
            />
          </Field>

          <Field label="Status" html-for="workcenter-status-field" required :error="workCenterErrors.status">
            <select
              id="workcenter-status-field"
              v-model="newWorkCenter.status"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.status ? true : undefined"
              @change="clearWorkCenterError('status')"
            >
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </Field>
        </div>

        <Field label="Remarks" html-for="workcenter-remarks">
          <textarea
            id="workcenter-remarks"
            v-model="newWorkCenter.remarks"
            rows="3"
            maxlength="500"
            placeholder="Optional notes about this workcenter"
            :class="textareaClasses"
          />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingWorkCenter" @click="showCreateWorkCenter = false">
            Cancel
          </Button>
          <Button type="submit" form="workcenter-form" :loading="savingWorkCenter">
            Create workcenter
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Create / edit workstation -->
    <Popup
      modern
      :title="editingStationId ? 'Edit workstation' : 'New workstation'"
      size="md"
      :visible="showStationForm"
      @update:visible="closeStationForm"
    >
      <form id="station-form" class="space-y-4" novalidate @submit.prevent="submitStation">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Name" html-for="station-name" required :error="stationErrors.name">
            <input
              id="station-name"
              v-model="stationForm.name"
              type="text"
              maxlength="255"
              placeholder="Assembly bench 1"
              :class="controlClasses"
              :aria-invalid="stationErrors.name ? true : undefined"
              @input="clearStationError('name')"
            />
          </Field>

          <Field label="Status" html-for="station-status" required :error="stationErrors.status">
            <select
              id="station-status"
              v-model="stationForm.status"
              :class="controlClasses"
              :aria-invalid="stationErrors.status ? true : undefined"
              @change="clearStationError('status')"
            >
              <option value="Active">Active</option>
              <option value="Idle">Idle</option>
              <option value="Under Maintenance">Under Maintenance</option>
              <option value="Inactive">Inactive</option>
            </select>
          </Field>

          <Field
            label="Capacity"
            html-for="station-capacity"
            required
            hint="Units the station can process per hour."
            :error="stationErrors.capacity"
          >
            <input
              id="station-capacity"
              v-model="stationForm.capacity"
              type="number"
              inputmode="numeric"
              min="0"
              step="1"
              placeholder="50"
              :class="controlClasses"
              :aria-invalid="stationErrors.capacity ? true : undefined"
              @input="clearStationError('capacity')"
            />
          </Field>

          <Field label="Workcenter" html-for="station-center">
            <select id="station-center" v-model="stationForm.work_center" :class="controlClasses">
              <option value="">Unassigned</option>
              <option v-for="center in workCenters" :key="center.id" :value="center.id">
                {{ center.name }}
              </option>
            </select>
          </Field>
        </div>

        <Field label="Description" html-for="station-description">
          <textarea
            id="station-description"
            v-model="stationForm.description"
            rows="3"
            maxlength="500"
            placeholder="What this workstation is used for"
            :class="textareaClasses"
          />
        </Field>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field label="Machine" html-for="station-machine" hint="Optional equipment assignment.">
            <select id="station-machine" v-model="stationForm.machines" :class="controlClasses">
              <option value="">None</option>
              <option v-for="machine in machineOptions" :key="machine" :value="machine">
                {{ machine }}
              </option>
            </select>
          </Field>

          <Field label="Tool" html-for="station-tool" hint="Optional tool assignment.">
            <select id="station-tool" v-model="stationForm.tools" :class="controlClasses">
              <option value="">None</option>
              <option v-for="tool in toolOptions" :key="tool" :value="tool">{{ tool }}</option>
            </select>
          </Field>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingStation" @click="closeStationForm">Cancel</Button>
          <Button type="submit" form="station-form" :loading="savingStation">
            {{ editingStationId ? 'Save changes' : 'Create workstation' }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- View workstation -->
    <Popup
      modern
      :title="viewStation?.name || 'Workstation'"
      size="sm"
      :visible="showViewStation"
      @update:visible="showViewStation = $event"
    >
      <dl v-if="viewStation" class="space-y-3">
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">Status</dt>
          <dd><Badge :tone="statusTone(viewStation.status)" dot>{{ viewStation.status }}</Badge></dd>
        </div>
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">Workcenter</dt>
          <dd class="text-sm font-medium text-fg">{{ centerName(viewStation.work_center) }}</dd>
        </div>
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">Capacity</dt>
          <dd class="text-sm font-medium text-fg tabular-nums">{{ viewStation.capacity }}</dd>
        </div>
        <div>
          <dt class="text-sm text-fg-muted">Description</dt>
          <dd class="mt-1 text-sm text-fg">{{ viewStation.description || '—' }}</dd>
        </div>
      </dl>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showViewStation = false">Close</Button>
        </div>
      </template>
    </Popup>

    <!-- Schedule maintenance -->
    <Popup
      modern
      title="Schedule maintenance"
      size="md"
      :visible="showMaintenanceForm"
      @update:visible="showMaintenanceForm = $event"
    >
      <form id="maintenance-form" class="space-y-4" novalidate @submit.prevent="submitMaintenance">
        <Field
          label="Workstation"
          html-for="maintenance-station"
          required
          :error="maintenanceErrors.workstation"
        >
          <select
            id="maintenance-station"
            v-model="maintenanceForm.workstation"
            :class="controlClasses"
            :aria-invalid="maintenanceErrors.workstation ? true : undefined"
            @change="clearMaintenanceError('workstation')"
          >
            <option value="">Select a workstation</option>
            <option v-for="station in workstations" :key="station.id" :value="station.id">
              {{ station.name }}
            </option>
          </select>
        </Field>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            label="Date"
            html-for="maintenance-date"
            required
            :error="maintenanceErrors.maintenance_date"
          >
            <input
              id="maintenance-date"
              v-model="maintenanceForm.maintenance_date"
              type="date"
              :class="controlClasses"
              :aria-invalid="maintenanceErrors.maintenance_date ? true : undefined"
              @input="clearMaintenanceError('maintenance_date')"
            />
          </Field>

          <Field
            label="Time"
            html-for="maintenance-time"
            required
            :error="maintenanceErrors.maintenance_time"
          >
            <input
              id="maintenance-time"
              v-model="maintenanceForm.maintenance_time"
              type="time"
              :class="controlClasses"
              :aria-invalid="maintenanceErrors.maintenance_time ? true : undefined"
              @input="clearMaintenanceError('maintenance_time')"
            />
          </Field>
        </div>

        <Field label="Recurrence" html-for="maintenance-recurrence">
          <select id="maintenance-recurrence" v-model="maintenanceForm.recurrence" :class="controlClasses">
            <option v-for="option in recurrenceOptions" :key="option" :value="option">
              {{ option }}
            </option>
          </select>
        </Field>

        <Field
          label="Description"
          html-for="maintenance-description"
          required
          :error="maintenanceErrors.description"
        >
          <textarea
            id="maintenance-description"
            v-model="maintenanceForm.description"
            rows="3"
            maxlength="500"
            placeholder="Describe the maintenance task"
            :class="textareaClasses"
            :aria-invalid="maintenanceErrors.description ? true : undefined"
            @input="clearMaintenanceError('description')"
          />
        </Field>

        <Field label="Maintenance staff" html-for="maintenance-staff" hint="Names or roles assigned to the task.">
          <input
            id="maintenance-staff"
            v-model="maintenanceForm.staff_notes"
            type="text"
            maxlength="255"
            placeholder="E.g. Electrical team"
            :class="controlClasses"
          />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingMaintenance" @click="showMaintenanceForm = false">
            Cancel
          </Button>
          <Button type="submit" form="maintenance-form" :loading="savingMaintenance">
            Schedule maintenance
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import axios from 'axios'
import { useAxios } from '@vueuse/integrations/useAxios'
import {
  Building2,
  CalendarClock,
  ChartColumn,
  ChevronRight,
  CircleAlert,
  Eye,
  Gauge,
  Pencil,
  Plus,
  Search,
  Timer,
  Trash2,
  Wrench,
  X,
} from '@lucide/vue'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import StatCard from '@/ui/StatCard.vue'
import Field from '@/ui/Field.vue'
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useTabQuery } from '@/composables/useTabQuery'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import type { TabItem } from '@/ui/tabs'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface WorkCenter {
  id: number
  name: string
  code: string
  location: string
  status: string
  remarks?: string | null
}

interface Workstation {
  id: number
  name: string
  status: string
  capacity: number
  description?: string | null
  work_center: number | null
  machines?: unknown
  tools?: unknown
}

interface Maintenance {
  id: number
  workstation: number
  maintenance_date: string
  maintenance_time: string
  recurrence: string
  description: string
  staff_notes?: string | null
}

const WORKCENTERS_URL = `${baseApiUrl}/workcentre/workcenters/`
const WORKSTATIONS_URL = `${baseApiUrl}/workcentre/workstations/`
const MAINTENANCES_URL = `${baseApiUrl}/workcentre/maintenances/`

const tabs: TabItem[] = [
  { label: 'Workcenters', value: 'workcenters' },
  { label: 'Performance', value: 'performance' },
  { label: 'Maintenance', value: 'maintenance' },
]

const { current, setTab } = useTabQuery(
  tabs.map((tab) => tab.value!),
  'workcenters',
)

const userStore = useUserStore()
const canManage = computed(() => userStore.user?.role === 'Production Manager')

const {
  data: workCentersData,
  isLoading: workCentersLoading,
  error: workCentersResponseError,
  execute: refetchWorkCenters,
} = useAxios<WorkCenter[]>(WORKCENTERS_URL)
const {
  data: workstationsData,
  isLoading: workstationsLoading,
  error: workstationsResponseError,
  execute: refetchWorkstations,
} = useAxios<Workstation[]>(WORKSTATIONS_URL)
const {
  data: maintenancesData,
  isLoading: maintenancesLoading,
  error: maintenancesResponseError,
  execute: refetchMaintenances,
} = useAxios<Maintenance[]>(MAINTENANCES_URL)

const workCenters = computed<WorkCenter[]>(() =>
  Array.isArray(workCentersData.value) ? workCentersData.value : [],
)
const workstations = computed<Workstation[]>(() =>
  Array.isArray(workstationsData.value) ? workstationsData.value : [],
)
const maintenances = computed<Maintenance[]>(() =>
  Array.isArray(maintenancesData.value) ? maintenancesData.value : [],
)

const workCentersError = computed(() => Boolean(workCentersResponseError.value))
const workstationsError = computed(() => Boolean(workstationsResponseError.value))
const maintenancesError = computed(() => Boolean(maintenancesResponseError.value))

/* ── Workcenters list ─────────────────────────────────────────────────── */

const workcenterSearch = ref('')
const workcenterStatus = ref('all')

const workcenterStatuses = computed(() =>
  Array.from(new Set(workCenters.value.map((center) => center.status).filter(Boolean))).sort(),
)

const hasWorkcenterFilters = computed(
  () => workcenterSearch.value.trim() !== '' || workcenterStatus.value !== 'all',
)

const filteredWorkCenters = computed(() => {
  const query = workcenterSearch.value.trim().toLowerCase()

  return workCenters.value.filter((center) => {
    if (workcenterStatus.value !== 'all' && center.status !== workcenterStatus.value) return false
    if (!query) return true
    return [center.name, center.code, center.location, center.remarks].some((value) =>
      (value ?? '').toLowerCase().includes(query),
    )
  })
})

const clearWorkcenterFilters = () => {
  workcenterSearch.value = ''
  workcenterStatus.value = 'all'
}

const stationCount = (centerId: number) =>
  workstations.value.filter((station) => station.work_center === centerId).length

const centerName = (centerId: number | null | undefined) =>
  workCenters.value.find((center) => center.id === centerId)?.name ?? 'Unassigned'

const stationName = (stationId: number) =>
  workstations.value.find((station) => station.id === stationId)?.name ?? `#${stationId}`

const statusTone = (status: string): BadgeTone => {
  switch ((status || '').toLowerCase()) {
    case 'active':
      return 'success'
    case 'idle':
      return 'warning'
    case 'under maintenance':
      return 'danger'
    case 'inactive':
      return 'neutral'
    default:
      return 'neutral'
  }
}

/* ── Workcenter details ───────────────────────────────────────────────── */

const showCenterDetails = ref(false)
const activeCenterId = ref<number | null>(null)

const activeCenter = computed(
  () => workCenters.value.find((center) => center.id === activeCenterId.value) ?? null,
)

const centerStations = computed(() =>
  workstations.value.filter((station) => station.work_center === activeCenterId.value),
)

const openWorkCenterDetails = (center: WorkCenter) => {
  activeCenterId.value = center.id
  showCenterDetails.value = true
}

/* ── Create workcenter ────────────────────────────────────────────────── */

const showCreateWorkCenter = ref(false)
const savingWorkCenter = ref(false)
const workCenterErrors = ref<Record<string, string>>({})

const newWorkCenter = reactive({
  name: '',
  code: '',
  location: '',
  status: 'Active',
  remarks: '',
})

const openCreateWorkCenter = () => {
  Object.assign(newWorkCenter, {
    name: '',
    code: '',
    location: '',
    status: 'Active',
    remarks: '',
  })
  workCenterErrors.value = {}
  showCreateWorkCenter.value = true
}

const clearWorkCenterError = (field: string) => {
  const next = { ...workCenterErrors.value }
  delete next[field]
  workCenterErrors.value = next
}

const createWorkCenter = async () => {
  if (savingWorkCenter.value) return

  const errors: Record<string, string> = {}
  if (!newWorkCenter.name.trim()) errors.name = 'A name is required'
  if (!newWorkCenter.code.trim()) errors.code = 'A code is required'
  if (!newWorkCenter.location.trim()) errors.location = 'A location is required'
  if (!newWorkCenter.status) errors.status = 'A status is required'

  workCenterErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
    return
  }

  savingWorkCenter.value = true
  try {
    await axios.post(WORKCENTERS_URL, {
      name: newWorkCenter.name.trim(),
      code: newWorkCenter.code.trim(),
      location: newWorkCenter.location.trim(),
      status: newWorkCenter.status,
      remarks: newWorkCenter.remarks.trim(),
    })
    await refetchWorkCenters()
    showCreateWorkCenter.value = false
    toast.success('Workcenter created', newWorkCenter.name.trim())
  } catch (error: any) {
    console.error('Failed to create workcenter:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      const mapped: Record<string, string> = {}
      for (const [field, value] of Object.entries(data)) {
        mapped[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
      workCenterErrors.value = mapped
    }
    toast.error('Could not create the workcenter', 'Please check the highlighted fields.')
  } finally {
    savingWorkCenter.value = false
  }
}

/* ── Workstation form ─────────────────────────────────────────────────── */

const showStationForm = ref(false)
const editingStationId = ref<number | null>(null)
const savingStation = ref(false)
const stationErrors = ref<Record<string, string>>({})

const stationForm = reactive({
  name: '',
  status: 'Active',
  capacity: '',
  description: '',
  work_center: '' as number | '',
  machines: '',
  tools: '',
})

const machineOptions = computed(() =>
  Array.from(
    new Set(
      workstations.value.flatMap((station) =>
        Array.isArray(station.machines) ? station.machines.map(String) : [],
      ),
    ),
  ).filter(Boolean),
)

const toolOptions = computed(() =>
  Array.from(
    new Set(
      workstations.value.flatMap((station) =>
        Array.isArray(station.tools) ? station.tools.map(String) : [],
      ),
    ),
  ).filter(Boolean),
)

const resetStationForm = () =>
  Object.assign(stationForm, {
    name: '',
    status: 'Active',
    capacity: '',
    description: '',
    work_center: '' as number | '',
    machines: '',
    tools: '',
  })

const openCreateStation = (centerId?: number) => {
  editingStationId.value = null
  stationErrors.value = {}
  resetStationForm()
  if (centerId) stationForm.work_center = centerId
  showStationForm.value = true
}

const openEditStation = (station: Workstation) => {
  editingStationId.value = station.id
  stationErrors.value = {}
  Object.assign(stationForm, {
    name: station.name ?? '',
    status: station.status || 'Active',
    capacity: String(station.capacity ?? ''),
    description: station.description ?? '',
    work_center: station.work_center ?? '',
    machines: Array.isArray(station.machines) ? (station.machines[0] ?? '') : '',
    tools: Array.isArray(station.tools) ? (station.tools[0] ?? '') : '',
  })
  showStationForm.value = true
}

const closeStationForm = () => {
  showStationForm.value = false
  stationErrors.value = {}
}

const clearStationError = (field: string) => {
  const next = { ...stationErrors.value }
  delete next[field]
  stationErrors.value = next
}

const submitStation = async () => {
  if (savingStation.value) return

  const errors: Record<string, string> = {}
  if (!stationForm.name.trim()) errors.name = 'A name is required'
  const capacity = Number(stationForm.capacity)
  if (stationForm.capacity === '') errors.capacity = 'Capacity is required'
  else if (!Number.isInteger(capacity) || capacity < 0) {
    errors.capacity = 'Enter a whole number of 0 or more'
  }
  if (!stationForm.status) errors.status = 'A status is required'

  stationErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
    return
  }

  const payload = {
    name: stationForm.name.trim(),
    status: stationForm.status,
    capacity,
    description: stationForm.description.trim(),
    work_center: stationForm.work_center === '' ? null : stationForm.work_center,
    machines: stationForm.machines,
    tools: stationForm.tools,
  }

  savingStation.value = true
  try {
    if (editingStationId.value) {
      await axios.put(`${WORKSTATIONS_URL}${editingStationId.value}/`, payload)
      toast.success('Workstation updated', payload.name)
    } else {
      await axios.post(WORKSTATIONS_URL, payload)
      toast.success('Workstation created', payload.name)
    }
    await refetchWorkstations()
    showStationForm.value = false
  } catch (error: any) {
    console.error('Failed to save workstation:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      const mapped: Record<string, string> = {}
      for (const [field, value] of Object.entries(data)) {
        mapped[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
      stationErrors.value = mapped
    }
    toast.error('Could not save the workstation', 'Please check the highlighted fields.')
  } finally {
    savingStation.value = false
  }
}

const deleteStation = async (station: Workstation) => {
  const confirmed = await confirmAction({
    title: 'Delete workstation?',
    message: `“${station.name}” will be removed permanently.`,
    confirmLabel: 'Delete workstation',
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${WORKSTATIONS_URL}${station.id}/`)
    await refetchWorkstations()
    toast.success('Workstation deleted', station.name)
  } catch (error) {
    console.error('Failed to delete workstation:', error)
    toast.error('Could not delete the workstation', 'Please try again.')
  }
}

/* ── View workstation ─────────────────────────────────────────────────── */

const showViewStation = ref(false)
const viewStationId = ref<number | null>(null)
const viewStation = computed(
  () => workstations.value.find((station) => station.id === viewStationId.value) ?? null,
)

const openViewStation = (station: Workstation) => {
  viewStationId.value = station.id
  showViewStation.value = true
}

/* ── Performance ──────────────────────────────────────────────────────── */

const selectedCenterName = ref('')
const stationSearch = ref('')

const workCenterNames = computed(() =>
  workCenters.value.map((center) => center.name).filter(Boolean),
)

const filteredStations = computed(() => {
  const query = stationSearch.value.trim().toLowerCase()
  const center = workCenters.value.find((item) => item.name === selectedCenterName.value)

  return workstations.value.filter((station) => {
    if (center && station.work_center !== center.id) return false
    if (!query) return true
    return [station.name, centerName(station.work_center), station.description].some((value) =>
      (value ?? '').toLowerCase().includes(query),
    )
  })
})

/* ── Maintenance ──────────────────────────────────────────────────────── */

const showMaintenanceForm = ref(false)
const savingMaintenance = ref(false)
const maintenanceErrors = ref<Record<string, string>>({})
const recurrenceOptions = ['None', 'Daily', 'Weekly', 'Monthly']

const maintenanceForm = reactive({
  workstation: '' as number | '',
  maintenance_date: '',
  maintenance_time: '',
  recurrence: 'None',
  description: '',
  staff_notes: '',
})

const openScheduleMaintenance = () => {
  Object.assign(maintenanceForm, {
    workstation: '',
    maintenance_date: '',
    maintenance_time: '',
    recurrence: 'None',
    description: '',
    staff_notes: '',
  })
  maintenanceErrors.value = {}
  showMaintenanceForm.value = true
}

const clearMaintenanceError = (field: string) => {
  const next = { ...maintenanceErrors.value }
  delete next[field]
  maintenanceErrors.value = next
}

const submitMaintenance = async () => {
  if (savingMaintenance.value) return

  const errors: Record<string, string> = {}
  if (!maintenanceForm.workstation) errors.workstation = 'Select a workstation'
  if (!maintenanceForm.maintenance_date) errors.maintenance_date = 'A date is required'
  if (!maintenanceForm.maintenance_time) errors.maintenance_time = 'A time is required'
  if (!maintenanceForm.description.trim()) errors.description = 'A description is required'

  maintenanceErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error('Check the highlighted fields', 'Some required details are missing.')
    return
  }

  savingMaintenance.value = true
  try {
    await axios.post(MAINTENANCES_URL, {
      workstation: maintenanceForm.workstation,
      maintenance_date: maintenanceForm.maintenance_date,
      maintenance_time: maintenanceForm.maintenance_time,
      recurrence: maintenanceForm.recurrence,
      description: maintenanceForm.description.trim(),
      staff_notes: maintenanceForm.staff_notes.trim(),
      assigned_staff: [],
    })
    await refetchMaintenances()
    showMaintenanceForm.value = false
    toast.success('Maintenance scheduled', formatDate(maintenanceForm.maintenance_date))
  } catch (error: any) {
    console.error('Failed to schedule maintenance:', error)
    const data = error?.response?.data
    if (data && typeof data === 'object') {
      const mapped: Record<string, string> = {}
      for (const [field, value] of Object.entries(data)) {
        mapped[field] = Array.isArray(value) ? value.join(' ') : String(value)
      }
      maintenanceErrors.value = mapped
    }
    toast.error('Could not schedule the maintenance', 'Please check the highlighted fields.')
  } finally {
    savingMaintenance.value = false
  }
}

/* ── Formatting ───────────────────────────────────────────────────────── */

const dateFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

const formatDate = (value: string) => {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : dateFormatter.format(date)
}

const formatTime = (value: string) => {
  if (!value) return '—'
  const [hours, minutes] = value.split(':')
  if (hours === undefined) return value
  const date = new Date()
  date.setHours(Number(hours), Number(minutes ?? 0), 0, 0)
  return new Intl.DateTimeFormat(undefined, { timeStyle: 'short' }).format(date)
}
</script>
