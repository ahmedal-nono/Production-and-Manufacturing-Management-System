<template>
  <div>
    <PageHeader
      :title="t('workcenters.title')"
      :description="t('workcenters.description')"
    />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <!-- ─── Workcenters ─────────────────────────────────────────────── -->
      <div v-if="current === 'workcenters'">
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div class="relative w-full sm:w-72">
              <label for="workcenter-search" class="sr-only">
                {{ t('workcenters.searchWorkcentersLabel') }}
              </label>
              <Search
                class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
                aria-hidden="true"
              />
              <input
                id="workcenter-search"
                v-model="workcenterSearch"
                type="search"
                :placeholder="t('workcenters.searchWorkcentersPlaceholder')"
                :class="searchControlClasses"
              />
            </div>

            <div class="w-full sm:w-44">
              <label for="workcenter-status" class="sr-only">
                {{ t('workcenters.filterStatus') }}
              </label>
              <select id="workcenter-status" v-model="workcenterStatus" :class="controlClasses">
                <option value="all">{{ t('workcenters.allStatuses') }}</option>
                <option v-for="status in workcenterStatuses" :key="status" :value="status">
                  {{ enumLabel('workcenterStatus', status) }}
                </option>
              </select>
            </div>
          </div>

          <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openCreateWorkCenter">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            {{ t('workcenters.newWorkcenter') }}
          </Button>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="workCentersLoading">
              {{ t('workcenters.loadingWorkcenters') }}
            </template>
            <template v-else>
              {{
                t(
                  'workcenters.showingWorkcenters',
                  { shown: filteredWorkCenters.length, total: workCenters.length },
                  workCenters.length,
                )
              }}<template v-if="workCenters.length">
                ·
                {{
                  t(
                    'workcenters.workstationCount',
                    { count: workstations.length },
                    workstations.length,
                  )
                }}
              </template>
            </template>
          </p>

          <Button v-if="hasWorkcenterFilters" variant="ghost" size="sm" @click="clearWorkcenterFilters">
            <template #icon><X class="size-4" aria-hidden="true" /></template>
            {{ t('workcenters.clearFilters') }}
          </Button>
        </div>

        <div
          v-if="workCentersError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ t('workcenters.loadWorkcentersFailed') }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchWorkCenters">
            {{ t('workcenters.retry') }}
          </Button>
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
          :title="
            hasWorkcenterFilters
              ? t('workcenters.emptyMatchTitle')
              : t('workcenters.emptyTitle')
          "
          :description="
            hasWorkcenterFilters
              ? t('workcenters.emptyMatchHint')
              : t('workcenters.emptyHint')
          "
        >
          <Button v-if="hasWorkcenterFilters" variant="secondary" size="sm" @click="clearWorkcenterFilters">
            {{ t('workcenters.clearFilters') }}
          </Button>
          <Button v-else-if="canManage" size="sm" @click="openCreateWorkCenter">
            {{ t('workcenters.newWorkcenter') }}
          </Button>
        </EmptyState>

        <ul v-else class="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <li v-for="center in filteredWorkCenters" :key="center.id">
            <button
              type="button"
              class="flex h-full w-full cursor-pointer flex-col rounded-card border border-line bg-surface p-4 text-start transition-colors hover:border-line-strong hover:bg-surface-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              @click="openWorkCenterDetails(center)"
            >
              <div class="flex w-full items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="truncate font-semibold text-fg">
                    <LocalizedText :en="center.name" :ar="center.name_ar" />
                  </p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    <LocalizedText
                      v-if="center.location || center.location_ar"
                      :en="center.location"
                      :ar="center.location_ar"
                      :show-missing="false"
                    />
                    <span v-else>{{ t('workcenters.noLocation') }}</span>
                  </p>
                </div>
                <Badge :tone="statusTone(center.status)">
                  {{ enumLabel('workcenterStatus', center.status || 'Inactive') }}
                </Badge>
              </div>

              <p class="mt-3 line-clamp-2 text-sm text-fg-muted">
                <LocalizedText
                  v-if="center.remarks || center.remarks_ar"
                  :en="center.remarks"
                  :ar="center.remarks_ar"
                  :show-missing="false"
                />
                <span v-else>{{ t('workcenters.noRemarks') }}</span>
              </p>

              <div class="mt-auto flex w-full flex-wrap items-center gap-2 pt-3 text-xs text-fg-subtle">
                <span v-if="center.code" class="rounded-full bg-surface-muted px-2 py-0.5 tabular-nums">
                  {{ center.code }}
                </span>
                <span class="inline-flex items-center gap-1">
                  <Wrench class="size-3.5" aria-hidden="true" />
                  {{
                    t(
                      'workcenters.workstationCount',
                      { count: stationCount(center.id) },
                      stationCount(center.id),
                    )
                  }}
                </span>
                <span class="ms-auto inline-flex items-center gap-1 text-accent">
                  {{ t('workcenters.open') }}
                  <ChevronRight class="size-3.5 rtl:-scale-x-100" aria-hidden="true" />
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
            <Field :label="t('workcenters.performance.workcenterLabel')" html-for="performance-center">
              <select
                id="performance-center"
                v-model="selectedCenterName"
                :class="controlClasses"
              >
                <option value="">{{ t('workcenters.performance.allWorkcenters') }}</option>
                <option
                  v-for="center in workCenterOptions"
                  :key="center.value"
                  :value="center.value"
                >
                  {{ center.label }}
                </option>
              </select>
            </Field>
          </div>

          <p class="text-xs text-fg-subtle sm:text-end">
            {{ t('workcenters.performance.snapshot') }}
          </p>
        </div>

        <div class="grid gap-3 sm:grid-cols-3">
          <StatCard
            :label="t('workcenters.performance.efficiency')"
            value="85%"
            :hint="t('workcenters.performance.efficiencyHint')"
            tone="success"
            :icon="Gauge"
          />
          <StatCard
            :label="t('workcenters.performance.downtime')"
            :value="t('workcenters.performance.downtimeValue')"
            :hint="t('workcenters.performance.downtimeHint')"
            tone="accent"
            :icon="Timer"
          />
          <StatCard
            :label="t('workcenters.performance.taskProgress')"
            value="65%"
            :hint="t('workcenters.performance.taskProgressHint')"
            tone="info"
            :icon="ChartColumn"
          />
        </div>

        <div class="mt-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div class="relative w-full sm:w-72">
            <label for="station-search" class="sr-only">
              {{ t('workcenters.performance.stationSearchLabel') }}
            </label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="station-search"
              v-model="stationSearch"
              type="search"
              :placeholder="t('workcenters.performance.stationSearchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>
          <p class="text-xs text-fg-subtle" aria-live="polite">
            {{
              t('workcenters.performance.showingStations', {
                shown: filteredStations.length,
                total: workstations.length,
              })
            }}
          </p>
        </div>

        <div
          v-if="workstationsError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ t('workcenters.performance.loadStationsFailed') }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchWorkstations">
            {{ t('workcenters.retry') }}
          </Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.workstation') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.status') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                    {{ t('workcenters.columns.capacity') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                    {{ t('workcenters.columns.workcenter') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('workcenters.columns.description') }}
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="workstationsLoading" :rows="4" :cols="5" />
                <tr v-else-if="!filteredStations.length">
                  <td colspan="5">
                    <EmptyState
                      :icon="Wrench"
                      :title="
                        stationSearch
                          ? t('workcenters.performance.stationsEmptyMatchTitle')
                          : t('workcenters.performance.stationsEmptyTitle')
                      "
                      :description="
                        stationSearch
                          ? t('workcenters.performance.stationsEmptyMatchHint')
                          : t('workcenters.performance.stationsEmptyHint')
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
                    <p class="font-medium text-fg">
                      <LocalizedText :en="station.name" :ar="station.name_ar" />
                    </p>
                    <p class="mt-0.5 text-xs text-fg-subtle lg:hidden">
                      {{ centerName(station.work_center) }}
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle xl:hidden">
                      <LocalizedText
                        v-if="station.description || station.description_ar"
                        :en="station.description"
                        :ar="station.description_ar"
                        :show-missing="false"
                      />
                      <span v-else>{{ t('workcenters.noDescription') }}</span>
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(station.status)" dot>
                      {{ enumLabel('workstationStatus', station.status) }}
                    </Badge>
                  </td>
                  <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                    {{ station.capacity }}
                  </td>
                  <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted lg:table-cell">
                    {{ centerName(station.work_center) }}
                  </td>
                  <td class="hidden max-w-[20rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">
                      {{
                        pickLocalized(station.description, station.description_ar) || '—'
                      }}
                    </p>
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
                  <p class="truncate text-sm font-semibold text-fg">
                    <LocalizedText :en="station.name" :ar="station.name_ar" />
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">{{ centerName(station.work_center) }}</p>
                </div>
                <Badge :tone="statusTone(station.status)" dot>
                  {{ enumLabel('workstationStatus', station.status) }}
                </Badge>
              </div>
              <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <dt class="text-fg-subtle">{{ t('workcenters.columns.capacity') }}</dt>
                  <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ station.capacity }}</dd>
                </div>
                <div>
                  <dt class="text-fg-subtle">{{ t('workcenters.columns.description') }}</dt>
                  <dd class="mt-0.5 line-clamp-2 text-fg-muted">
                    {{ pickLocalized(station.description, station.description_ar) || '—' }}
                  </dd>
                </div>
              </dl>
            </li>
          </ul>

          <EmptyState
            v-if="!workstationsLoading && !filteredStations.length"
            class="md:hidden"
            :icon="Wrench"
            :title="
              stationSearch
                ? t('workcenters.performance.stationsEmptyMatchTitle')
                : t('workcenters.performance.stationsEmptyTitle')
            "
            :description="t('workcenters.performance.stationsEmptyHint')"
          />
        </div>
      </div>

      <!-- ─── Maintenance ─────────────────────────────────────────────── -->
      <div v-else>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-fg-subtle" aria-live="polite">
            <template v-if="maintenancesLoading">
              {{ t('workcenters.maintenance.loading') }}
            </template>
            <template v-else>
              {{
                t(
                  'workcenters.maintenance.scheduledCount',
                  { count: maintenances.length },
                  maintenances.length,
                )
              }}
            </template>
          </p>

          <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openScheduleMaintenance">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            {{ t('workcenters.maintenance.newMaintenance') }}
          </Button>
        </div>

        <div
          v-if="maintenancesError"
          role="alert"
          class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
        >
          <p class="flex items-start gap-2">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ t('workcenters.maintenance.loadFailed') }}</span>
          </p>
          <Button variant="secondary" size="sm" @click="refetchMaintenances">
            {{ t('workcenters.retry') }}
          </Button>
        </div>

        <div v-else class="mt-3">
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.workstation') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.date') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                    {{ t('workcenters.columns.time') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('workcenters.columns.recurrence') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.description') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold 2xl:table-cell">
                    {{ t('workcenters.columns.staffNotes') }}
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <SkeletonRows v-if="maintenancesLoading" :rows="4" :cols="6" />
                <tr v-else-if="!maintenances.length">
                  <td colspan="6">
                    <EmptyState
                      :icon="CalendarClock"
                      :title="t('workcenters.maintenance.emptyTitle')"
                      :description="t('workcenters.maintenance.emptyHint')"
                    >
                      <Button v-if="canManage" size="sm" @click="openScheduleMaintenance">
                        {{ t('workcenters.maintenance.newMaintenance') }}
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
                      #{{ main.workstation }} · {{ enumLabel('recurrence', main.recurrence) }}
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
                      {{ enumLabel('recurrence', main.recurrence) }}
                    </Badge>
                  </td>
                  <td class="max-w-[20rem] px-3 py-3">
                    <p class="line-clamp-2 text-fg-muted">
                      <LocalizedText :en="main.description" :ar="main.description_ar" />
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle 2xl:hidden">
                      {{
                        pickLocalized(main.staff_notes, main.staff_notes_ar) ||
                        t('workcenters.noStaffNotes')
                      }}
                    </p>
                  </td>
                  <td class="hidden max-w-[16rem] px-3 py-3 2xl:table-cell">
                    <p class="truncate text-fg-muted">
                      {{ pickLocalized(main.staff_notes, main.staff_notes_ar) || '—' }}
                    </p>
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
                  {{ enumLabel('recurrence', main.recurrence) }}
                </Badge>
              </div>
              <p class="mt-3 text-sm text-fg-muted">
                <LocalizedText :en="main.description" :ar="main.description_ar" />
              </p>
              <p
                v-if="main.staff_notes || main.staff_notes_ar"
                class="mt-1 text-xs text-fg-subtle"
              >
                {{
                  t('workcenters.maintenance.staffLabel', {
                    name: pickLocalized(main.staff_notes, main.staff_notes_ar),
                  })
                }}
              </p>
            </li>
          </ul>

          <EmptyState
            v-if="!maintenancesLoading && !maintenances.length"
            class="md:hidden"
            :icon="CalendarClock"
            :title="t('workcenters.maintenance.emptyTitle')"
            :description="t('workcenters.maintenance.emptyHint')"
          >
            <Button v-if="canManage" size="sm" @click="openScheduleMaintenance">
              {{ t('workcenters.maintenance.newMaintenance') }}
            </Button>
          </EmptyState>
        </div>
      </div>
    </div>

    <!-- Workcenter details -->
    <Popup
      :title="
        activeCenter
          ? pickLocalized(activeCenter.name, activeCenter.name_ar)
          : t('workcenters.title')
      "
      size="xl"
      :visible="showCenterDetails"
      @update:visible="showCenterDetails = $event"
    >
      <div v-if="activeCenter" class="space-y-5">
        <dl class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">{{ t('workcenters.details.code') }}</dt>
            <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ activeCenter.code || '—' }}</dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">{{ t('workcenters.details.location') }}</dt>
            <dd class="mt-0.5 font-medium text-fg">
              {{ pickLocalized(activeCenter.location, activeCenter.location_ar) || '—' }}
            </dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">{{ t('workcenters.details.status') }}</dt>
            <dd class="mt-1">
              <Badge :tone="statusTone(activeCenter.status)">
                {{ enumLabel('workcenterStatus', activeCenter.status || 'Inactive') }}
              </Badge>
            </dd>
          </div>
          <div class="rounded-card border border-line bg-surface-muted/60 p-3">
            <dt class="text-xs text-fg-subtle">{{ t('workcenters.details.workstations') }}</dt>
            <dd class="mt-0.5 font-medium text-fg tabular-nums">{{ centerStations.length }}</dd>
          </div>
        </dl>

        <div>
          <p class="text-xs text-fg-subtle">{{ t('workcenters.details.remarks') }}</p>
          <p class="mt-1 text-sm text-fg-muted">
            <LocalizedText
              v-if="activeCenter.remarks || activeCenter.remarks_ar"
              :en="activeCenter.remarks"
              :ar="activeCenter.remarks_ar"
              :show-missing="false"
            />
            <span v-else>{{ t('workcenters.noRemarks') }}</span>
          </p>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">
            {{ t('workcenters.details.workstationsTitle') }}
          </h3>
          <Button v-if="canManage" size="sm" @click="openCreateStation(activeCenter.id)">
            <template #icon><Plus class="size-4" aria-hidden="true" /></template>
            {{ t('workcenters.details.addWorkstation') }}
          </Button>
        </div>

        <p v-if="workstationsLoading" class="text-sm text-fg-muted">
          {{ t('workcenters.details.loadingWorkstations') }}
        </p>

        <div v-else-if="!centerStations.length" class="rounded-card border border-dashed border-line">
          <EmptyState
            :icon="Wrench"
            :title="t('workcenters.details.emptyTitle')"
            :description="t('workcenters.details.emptyHint')"
          >
            <Button v-if="canManage" size="sm" @click="openCreateStation(activeCenter.id)">
              {{ t('workcenters.details.addWorkstation') }}
            </Button>
          </EmptyState>
        </div>

        <div v-else>
          <div class="hidden overflow-x-auto rounded-card border border-line md:block">
            <table class="w-full text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.workstation') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 font-semibold">
                    {{ t('workcenters.columns.status') }}
                  </th>
                  <th scope="col" class="px-3 py-2.5 text-end font-semibold">
                    {{ t('workcenters.columns.capacity') }}
                  </th>
                  <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                    {{ t('workcenters.columns.description') }}
                  </th>
                  <th v-if="canManage" scope="col" class="px-2 py-2.5 text-end font-semibold">
                    <span class="sr-only">{{ t('workcenters.columns.actions') }}</span>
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
                    <p class="font-medium text-fg">
                      <LocalizedText :en="station.name" :ar="station.name_ar" />
                    </p>
                    <p class="mt-0.5 line-clamp-1 text-xs text-fg-subtle xl:hidden">
                      <LocalizedText
                        v-if="station.description || station.description_ar"
                        :en="station.description"
                        :ar="station.description_ar"
                        :show-missing="false"
                      />
                      <span v-else>{{ t('workcenters.noDescription') }}</span>
                    </p>
                  </td>
                  <td class="px-3 py-3">
                    <Badge :tone="statusTone(station.status)" dot>
                      {{ enumLabel('workstationStatus', station.status) }}
                    </Badge>
                  </td>
                  <td class="px-3 py-3 text-end text-fg-muted tabular-nums">
                    {{ station.capacity }}
                  </td>
                  <td class="hidden max-w-[18rem] px-3 py-3 xl:table-cell">
                    <p class="truncate text-fg-muted">
                      {{ pickLocalized(station.description, station.description_ar) || '—' }}
                    </p>
                  </td>
                  <td v-if="canManage" class="px-2 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <IconButton
                        :label="
                          t('workcenters.details.viewAria', {
                            name: pickLocalized(station.name, station.name_ar),
                          })
                        "
                        size="sm"
                        @click="openViewStation(station)"
                      >
                        <Eye class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="
                          t('workcenters.details.editAria', {
                            name: pickLocalized(station.name, station.name_ar),
                          })
                        "
                        size="sm"
                        @click="openEditStation(station)"
                      >
                        <Pencil class="size-4" aria-hidden="true" />
                      </IconButton>
                      <IconButton
                        :label="
                          t('workcenters.details.deleteAria', {
                            name: pickLocalized(station.name, station.name_ar),
                          })
                        "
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
                  <p class="truncate text-sm font-semibold text-fg">
                    <LocalizedText :en="station.name" :ar="station.name_ar" />
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{
                      t('workcenters.details.capacityLine', {
                        capacity: station.capacity,
                        description:
                          pickLocalized(station.description, station.description_ar) ||
                          t('workcenters.noDescription'),
                      })
                    }}
                  </p>
                </div>
                <Badge :tone="statusTone(station.status)" dot>
                  {{ enumLabel('workstationStatus', station.status) }}
                </Badge>
              </div>
              <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
                <Button variant="secondary" size="sm" @click="openViewStation(station)">
                  {{ t('actions.view') }}
                </Button>
                <Button variant="secondary" size="sm" @click="openEditStation(station)">
                  {{ t('actions.edit') }}
                </Button>
                <Button variant="danger" size="sm" @click="deleteStation(station)">
                  {{ t('actions.delete') }}
                </Button>
              </div>
            </li>
          </ul>
        </div>
      </div>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showCenterDetails = false">
            {{ t('workcenters.close') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Create workcenter -->
    <Popup
      :title="t('workcenters.workcenterForm.title')"
      size="md"
      :visible="showCreateWorkCenter"
      @update:visible="showCreateWorkCenter = $event"
    >
      <form id="workcenter-form" class="space-y-4" novalidate @submit.prevent="createWorkCenter">
        <div class="grid gap-4 sm:grid-cols-2">
          <BilingualField
            id="workcenter-name"
            v-model="newWorkCenter.name"
            :ar="newWorkCenter.nameAr"
            :label="t('workcenters.workcenterForm.fields.name')"
            required
            :placeholder="t('workcenters.workcenterForm.placeholders.name')"
            :error="workCenterErrors.name"
            @update:ar="newWorkCenter.nameAr = $event"
          />

          <Field
            :label="t('workcenters.workcenterForm.fields.code')"
            html-for="workcenter-code"
            required
            :error="workCenterErrors.code"
          >
            <input
              id="workcenter-code"
              v-model="newWorkCenter.code"
              type="text"
              maxlength="255"
              :placeholder="t('workcenters.workcenterForm.placeholders.code')"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.code ? true : undefined"
              @input="clearWorkCenterError('code')"
            />
          </Field>

          <BilingualField
            id="workcenter-location"
            v-model="newWorkCenter.location"
            :ar="newWorkCenter.locationAr"
            :label="t('workcenters.workcenterForm.fields.location')"
            required
            :placeholder="t('workcenters.workcenterForm.placeholders.location')"
            :error="workCenterErrors.location"
            @update:ar="newWorkCenter.locationAr = $event"
          />

          <Field
            :label="t('workcenters.workcenterForm.fields.status')"
            html-for="workcenter-status-field"
            required
            :error="workCenterErrors.status"
          >
            <select
              id="workcenter-status-field"
              v-model="newWorkCenter.status"
              :class="controlClasses"
              :aria-invalid="workCenterErrors.status ? true : undefined"
              @change="clearWorkCenterError('status')"
            >
              <option value="Active">{{ enumLabel('workcenterStatus', 'Active') }}</option>
              <option value="Inactive">{{ enumLabel('workcenterStatus', 'Inactive') }}</option>
            </select>
          </Field>
        </div>

        <TranslationTabs
          id="workcenter-remarks"
          v-model="newWorkCenter.remarks"
          :ar="newWorkCenter.remarksAr"
          :label="t('workcenters.workcenterForm.fields.remarks')"
          :placeholder="t('workcenters.workcenterForm.placeholders.remarks')"
          :rows="3"
          @update:ar="newWorkCenter.remarksAr = $event"
        />
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingWorkCenter" @click="showCreateWorkCenter = false">
            {{ t('actions.cancel') }}
          </Button>
          <Button type="submit" form="workcenter-form" :loading="savingWorkCenter">
            {{ t('workcenters.workcenterForm.create') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Create / edit workstation -->
    <Popup
      :title="
        editingStationId
          ? t('workcenters.stationForm.titleEdit')
          : t('workcenters.stationForm.titleNew')
      "
      size="md"
      :visible="showStationForm"
      @update:visible="closeStationForm"
    >
      <form id="station-form" class="space-y-4" novalidate @submit.prevent="submitStation">
        <div class="grid gap-4 sm:grid-cols-2">
          <BilingualField
            id="station-name"
            v-model="stationForm.name"
            :ar="stationForm.nameAr"
            :label="t('workcenters.stationForm.fields.name')"
            required
            :placeholder="t('workcenters.stationForm.placeholders.name')"
            :error="stationErrors.name"
            @update:ar="stationForm.nameAr = $event"
          />

          <Field
            :label="t('workcenters.stationForm.fields.status')"
            html-for="station-status"
            required
            :error="stationErrors.status"
          >
            <select
              id="station-status"
              v-model="stationForm.status"
              :class="controlClasses"
              :aria-invalid="stationErrors.status ? true : undefined"
              @change="clearStationError('status')"
            >
              <option value="Active">{{ enumLabel('workstationStatus', 'Active') }}</option>
              <option value="Idle">{{ enumLabel('workstationStatus', 'Idle') }}</option>
              <option value="Under Maintenance">
                {{ enumLabel('workstationStatus', 'Under Maintenance') }}
              </option>
              <option value="Inactive">{{ enumLabel('workstationStatus', 'Inactive') }}</option>
            </select>
          </Field>

          <Field
            :label="t('workcenters.stationForm.fields.capacity')"
            html-for="station-capacity"
            required
            :hint="t('workcenters.stationForm.capacityHint')"
            :error="stationErrors.capacity"
          >
            <input
              id="station-capacity"
              v-model="stationForm.capacity"
              type="number"
              inputmode="numeric"
              min="0"
              step="1"
              :placeholder="t('workcenters.stationForm.placeholders.capacity')"
              :class="controlClasses"
              :aria-invalid="stationErrors.capacity ? true : undefined"
              @input="clearStationError('capacity')"
            />
          </Field>

          <Field :label="t('workcenters.stationForm.fields.workcenter')" html-for="station-center">
            <select id="station-center" v-model="stationForm.work_center" :class="controlClasses">
              <option value="">{{ t('workcenters.unassigned') }}</option>
              <option v-for="center in workCenters" :key="center.id" :value="center.id">
                {{ pickLocalized(center.name, center.name_ar) }}
              </option>
            </select>
          </Field>
        </div>

        <TranslationTabs
          id="station-description"
          v-model="stationForm.description"
          :ar="stationForm.descriptionAr"
          :label="t('workcenters.stationForm.fields.description')"
          :placeholder="t('workcenters.stationForm.placeholders.description')"
          :rows="3"
          @update:ar="stationForm.descriptionAr = $event"
        />

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('workcenters.stationForm.machines')"
            html-for="station-machine"
            :hint="t('workcenters.stationForm.machinesHint')"
          >
            <select id="station-machine" v-model="stationForm.machines" :class="controlClasses">
              <option value="">{{ t('workcenters.none') }}</option>
              <option v-for="machine in machineOptions" :key="machine" :value="machine">
                {{ machine }}
              </option>
            </select>
          </Field>

          <Field
            :label="t('workcenters.stationForm.tools')"
            html-for="station-tool"
            :hint="t('workcenters.stationForm.toolsHint')"
          >
            <select id="station-tool" v-model="stationForm.tools" :class="controlClasses">
              <option value="">{{ t('workcenters.none') }}</option>
              <option v-for="tool in toolOptions" :key="tool" :value="tool">{{ tool }}</option>
            </select>
          </Field>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingStation" @click="closeStationForm">
            {{ t('actions.cancel') }}
          </Button>
          <Button type="submit" form="station-form" :loading="savingStation">
            {{
              editingStationId
                ? t('workcenters.stationForm.save')
                : t('workcenters.stationForm.create')
            }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- View workstation -->
    <Popup
      :title="
        viewStation
          ? pickLocalized(viewStation.name, viewStation.name_ar)
          : t('workcenters.viewStation.title')
      "
      size="sm"
      :visible="showViewStation"
      @update:visible="showViewStation = $event"
    >
      <dl v-if="viewStation" class="space-y-3">
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">{{ t('workcenters.columns.status') }}</dt>
          <dd>
            <Badge :tone="statusTone(viewStation.status)" dot>
              {{ enumLabel('workstationStatus', viewStation.status) }}
            </Badge>
          </dd>
        </div>
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">{{ t('workcenters.columns.workcenter') }}</dt>
          <dd class="text-sm font-medium text-fg">{{ centerName(viewStation.work_center) }}</dd>
        </div>
        <div class="flex items-baseline justify-between gap-3">
          <dt class="text-sm text-fg-muted">{{ t('workcenters.columns.capacity') }}</dt>
          <dd class="text-sm font-medium text-fg tabular-nums">{{ viewStation.capacity }}</dd>
        </div>
        <div>
          <dt class="text-sm text-fg-muted">{{ t('workcenters.columns.description') }}</dt>
          <dd class="mt-1 text-sm text-fg">
            {{ pickLocalized(viewStation.description, viewStation.description_ar) || '—' }}
          </dd>
        </div>
      </dl>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showViewStation = false">
            {{ t('workcenters.close') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Schedule maintenance -->
    <Popup
      :title="t('workcenters.maintenance.formTitle')"
      size="md"
      :visible="showMaintenanceForm"
      @update:visible="showMaintenanceForm = $event"
    >
      <form id="maintenance-form" class="space-y-4" novalidate @submit.prevent="submitMaintenance">
        <Field
          :label="t('workcenters.maintenance.fields.workstation')"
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
            <option value="">{{ t('workcenters.maintenance.placeholders.selectWorkstation') }}</option>
            <option v-for="station in workstations" :key="station.id" :value="station.id">
              {{ pickLocalized(station.name, station.name_ar) }}
            </option>
          </select>
        </Field>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field
            :label="t('workcenters.maintenance.fields.date')"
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
            :label="t('workcenters.maintenance.fields.time')"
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

        <Field :label="t('workcenters.maintenance.fields.recurrence')" html-for="maintenance-recurrence">
          <select id="maintenance-recurrence" v-model="maintenanceForm.recurrence" :class="controlClasses">
            <option v-for="option in recurrenceOptions" :key="option" :value="option">
              {{ enumLabel('recurrence', option) }}
            </option>
          </select>
        </Field>

        <TranslationTabs
          id="maintenance-description"
          v-model="maintenanceForm.description"
          :ar="maintenanceForm.descriptionAr"
          :label="t('workcenters.maintenance.fields.description')"
          :placeholder="t('workcenters.maintenance.placeholders.description')"
          :error="maintenanceErrors.description"
          :rows="3"
          @update:ar="maintenanceForm.descriptionAr = $event"
        />

        <BilingualField
          id="maintenance-staff"
          v-model="maintenanceForm.staff_notes"
          :ar="maintenanceForm.staffNotesAr"
          :label="t('workcenters.maintenance.fields.staff')"
          :placeholder="t('workcenters.maintenance.placeholders.staff')"
          :hint="t('workcenters.maintenance.staffHint')"
          @update:ar="maintenanceForm.staffNotesAr = $event"
        />
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="savingMaintenance" @click="showMaintenanceForm = false">
            {{ t('actions.cancel') }}
          </Button>
          <Button type="submit" form="maintenance-form" :loading="savingMaintenance">
            {{ t('workcenters.maintenance.schedule') }}
          </Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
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
import BilingualField from '@/ui/BilingualField.vue'
import TranslationTabs from '@/ui/TranslationTabs.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useTabQuery } from '@/composables/useTabQuery'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()
const { date: formatDate, time } = useFormatters()

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface WorkCenter {
  id: number
  name: string
  name_ar?: string | null
  code: string
  location: string
  location_ar?: string | null
  status: string
  remarks?: string | null
  remarks_ar?: string | null
}

interface Workstation {
  id: number
  name: string
  name_ar?: string | null
  status: string
  capacity: number
  description?: string | null
  description_ar?: string | null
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
  description_ar?: string | null
  staff_notes?: string | null
  staff_notes_ar?: string | null
}

const WORKCENTERS_URL = `${baseApiUrl}/workcentre/workcenters/`
const WORKSTATIONS_URL = `${baseApiUrl}/workcentre/workstations/`
const MAINTENANCES_URL = `${baseApiUrl}/workcentre/maintenances/`

const tabs = computed<TabItem[]>(() => [
  { label: t('workcenters.tabs.workcenters'), value: 'workcenters' },
  { label: t('workcenters.tabs.performance'), value: 'performance' },
  { label: t('workcenters.tabs.maintenance'), value: 'maintenance' },
])

const { current, setTab } = useTabQuery(['workcenters', 'performance', 'maintenance'], 'workcenters')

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
    return [
      center.name,
      center.name_ar,
      center.code,
      center.location,
      center.location_ar,
      center.remarks,
      center.remarks_ar,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
  })
})

const clearWorkcenterFilters = () => {
  workcenterSearch.value = ''
  workcenterStatus.value = 'all'
}

const stationCount = (centerId: number) =>
  workstations.value.filter((station) => station.work_center === centerId).length

const centerName = (centerId: number | null | undefined) => {
  const center = workCenters.value.find((item) => item.id === centerId)
  return center ? pickLocalized(center.name, center.name_ar) : t('workcenters.unassigned')
}

const stationName = (stationId: number) => {
  const station = workstations.value.find((item) => item.id === stationId)
  return station ? pickLocalized(station.name, station.name_ar) : `#${stationId}`
}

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
  nameAr: '',
  code: '',
  location: '',
  locationAr: '',
  status: 'Active',
  remarks: '',
  remarksAr: '',
})

const openCreateWorkCenter = () => {
  Object.assign(newWorkCenter, {
    name: '',
    nameAr: '',
    code: '',
    location: '',
    locationAr: '',
    status: 'Active',
    remarks: '',
    remarksAr: '',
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
  if (!newWorkCenter.name.trim()) {
    errors.name = t('workcenters.workcenterForm.errors.name')
  }
  if (!newWorkCenter.code.trim()) {
    errors.code = t('workcenters.workcenterForm.errors.code')
  }
  if (!newWorkCenter.location.trim()) {
    errors.location = t('workcenters.workcenterForm.errors.location')
  }
  if (!newWorkCenter.status) {
    errors.status = t('workcenters.workcenterForm.errors.status')
  }

  workCenterErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error(t('validation.fixErrors'), t('validation.required'))
    return
  }

  savingWorkCenter.value = true
  try {
    await axios.post(WORKCENTERS_URL, {
      name: newWorkCenter.name.trim(),
      name_ar: newWorkCenter.nameAr.trim(),
      code: newWorkCenter.code.trim(),
      location: newWorkCenter.location.trim(),
      location_ar: newWorkCenter.locationAr.trim(),
      status: newWorkCenter.status,
      remarks: newWorkCenter.remarks.trim(),
      remarks_ar: newWorkCenter.remarksAr.trim(),
    })
    await refetchWorkCenters()
    showCreateWorkCenter.value = false
    toast.success(
      t('workcenters.workcenterForm.toasts.created'),
      pickLocalized(newWorkCenter.name.trim(), newWorkCenter.nameAr.trim()),
    )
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
    toast.error(
      t('workcenters.workcenterForm.errors.createFailed'),
      t('validation.fixErrors'),
    )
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
  nameAr: '',
  status: 'Active',
  capacity: '',
  description: '',
  descriptionAr: '',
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
    nameAr: '',
    status: 'Active',
    capacity: '',
    description: '',
    descriptionAr: '',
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
    nameAr: station.name_ar ?? '',
    status: station.status || 'Active',
    capacity: String(station.capacity ?? ''),
    description: station.description ?? '',
    descriptionAr: station.description_ar ?? '',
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
  if (!stationForm.name.trim()) {
    errors.name = t('workcenters.stationForm.errors.name')
  }
  const capacity = Number(stationForm.capacity)
  if (stationForm.capacity === '') {
    errors.capacity = t('workcenters.stationForm.errors.capacityRequired')
  } else if (!Number.isInteger(capacity) || capacity < 0) {
    errors.capacity = t('workcenters.stationForm.errors.capacityInvalid')
  }
  if (!stationForm.status) {
    errors.status = t('workcenters.stationForm.errors.status')
  }

  stationErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error(t('validation.fixErrors'), t('validation.required'))
    return
  }

  const payload = {
    name: stationForm.name.trim(),
    name_ar: stationForm.nameAr.trim(),
    status: stationForm.status,
    capacity,
    description: stationForm.description.trim(),
    description_ar: stationForm.descriptionAr.trim(),
    work_center: stationForm.work_center === '' ? null : stationForm.work_center,
    machines: stationForm.machines,
    tools: stationForm.tools,
  }

  savingStation.value = true
  try {
    if (editingStationId.value) {
      await axios.put(`${WORKSTATIONS_URL}${editingStationId.value}/`, payload)
      toast.success(
        t('workcenters.stationForm.toasts.updated'),
        pickLocalized(payload.name, payload.name_ar),
      )
    } else {
      await axios.post(WORKSTATIONS_URL, payload)
      toast.success(
        t('workcenters.stationForm.toasts.created'),
        pickLocalized(payload.name, payload.name_ar),
      )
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
    toast.error(
      t('workcenters.stationForm.errors.saveFailed'),
      t('validation.fixErrors'),
    )
  } finally {
    savingStation.value = false
  }
}

const deleteStation = async (station: Workstation) => {
  const confirmed = await confirmAction({
    title: t('workcenters.stationForm.deleteTitle'),
    message: t('workcenters.stationForm.deleteMessage', {
      name: pickLocalized(station.name, station.name_ar),
    }),
    confirmLabel: t('workcenters.stationForm.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${WORKSTATIONS_URL}${station.id}/`)
    await refetchWorkstations()
    toast.success(
      t('workcenters.stationForm.deleted'),
      pickLocalized(station.name, station.name_ar),
    )
  } catch (error) {
    console.error('Failed to delete workstation:', error)
    toast.error(
      t('workcenters.stationForm.deleteFailed'),
      t('workcenters.maintenance.toasts.tryAgain'),
    )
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

const workCenterOptions = computed(() =>
  workCenters.value
    .filter((center) => Boolean(center.name))
    .map((center) => ({
      value: center.name,
      label: pickLocalized(center.name, center.name_ar),
    })),
)

const filteredStations = computed(() => {
  const query = stationSearch.value.trim().toLowerCase()
  const center = workCenters.value.find((item) => item.name === selectedCenterName.value)

  return workstations.value.filter((station) => {
    if (center && station.work_center !== center.id) return false
    if (!query) return true
    return [
      station.name,
      station.name_ar,
      centerName(station.work_center),
      station.description,
      station.description_ar,
    ].some((value) => (value ?? '').toLowerCase().includes(query))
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
  descriptionAr: '',
  staff_notes: '',
  staffNotesAr: '',
})

const openScheduleMaintenance = () => {
  Object.assign(maintenanceForm, {
    workstation: '',
    maintenance_date: '',
    maintenance_time: '',
    recurrence: 'None',
    description: '',
    descriptionAr: '',
    staff_notes: '',
    staffNotesAr: '',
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
  if (!maintenanceForm.workstation) {
    errors.workstation = t('workcenters.maintenance.errors.workstation')
  }
  if (!maintenanceForm.maintenance_date) {
    errors.maintenance_date = t('workcenters.maintenance.errors.date')
  }
  if (!maintenanceForm.maintenance_time) {
    errors.maintenance_time = t('workcenters.maintenance.errors.time')
  }
  if (!maintenanceForm.description.trim()) {
    errors.description = t('workcenters.maintenance.errors.description')
  }

  maintenanceErrors.value = errors
  if (Object.keys(errors).length) {
    toast.error(t('validation.fixErrors'), t('validation.required'))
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
      description_ar: maintenanceForm.descriptionAr.trim(),
      staff_notes: maintenanceForm.staff_notes.trim(),
      staff_notes_ar: maintenanceForm.staffNotesAr.trim(),
      assigned_staff: [],
    })
    await refetchMaintenances()
    showMaintenanceForm.value = false
    toast.success(
      t('workcenters.maintenance.toasts.scheduled'),
      formatDate(maintenanceForm.maintenance_date),
    )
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
    toast.error(
      t('workcenters.maintenance.toasts.scheduleFailed'),
      t('workcenters.maintenance.toasts.tryAgain'),
    )
  } finally {
    savingMaintenance.value = false
  }
}

/* ── Formatting ───────────────────────────────────────────────────────── */

const formatTime = (value: string) => {
  if (!value) return '—'
  const [hours, minutes] = value.split(':')
  if (hours === undefined) return value
  const date = new Date()
  date.setHours(Number(hours), Number(minutes ?? 0), 0, 0)
  return time(date)
}
</script>
