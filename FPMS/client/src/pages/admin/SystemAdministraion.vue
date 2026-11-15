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
      <div v-if="current === 'system'" class="grid gap-4 lg:grid-cols-2">
        <Card title="System performance" subtitle="Live metrics from the application host">
          <template #actions>
            <Badge :tone="healthTone" dot>{{ healthLabel }}</Badge>
          </template>

          <dl class="divide-y divide-line">
            <div
              v-for="metric in healthRows"
              :key="metric.label"
              class="flex items-center justify-between gap-3 py-2.5"
            >
              <dt class="text-sm text-fg-muted">{{ metric.label }}</dt>
              <dd
                :class="[
                  'tabular text-sm font-semibold',
                  metric.danger ? 'text-danger' : 'text-fg',
                ]"
              >
                {{ metric.value }}
              </dd>
            </div>
          </dl>

          <p class="mt-3 text-xs text-fg-subtle">
            Last updated: {{ formatDateTime(healthMetrics.timestamp) }}
          </p>
        </Card>

        <Card
          title="Web vitals"
          :subtitle="`Browser samples � last ${rumSummary.window_days} days`"
        >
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
                class="rounded-control bg-surface-muted p-3"
              >
                <p class="text-xs text-fg-subtle">{{ metric.name }}</p>
                <p :class="['tabular mt-1 text-sm font-semibold', metric.color]">
                  {{ metric.value }}
                </p>
              </div>
              <div class="rounded-control bg-surface-muted p-3">
                <p class="text-xs text-fg-subtle">Samples</p>
                <p class="tabular mt-1 text-sm font-semibold text-fg">
                  {{ rumSummary.sample_count }}
                </p>
              </div>
            </div>

            <details v-if="rumSummary.pages.length" class="mt-4">
              <summary class="cursor-pointer text-sm font-medium text-fg-muted">
                Top pages (p75)
              </summary>
              <div class="mt-2 overflow-x-auto">
                <table class="w-full min-w-[420px] text-left text-sm">
                  <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                    <tr>
                      <th class="px-3 py-2 font-semibold">Page</th>
                      <th class="px-3 py-2 font-semibold">LCP</th>
                      <th class="px-3 py-2 font-semibold">CLS</th>
                      <th class="px-3 py-2 font-semibold">INP</th>
                      <th class="px-3 py-2 font-semibold">Count</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-line">
                    <tr v-for="page in rumSummary.pages" :key="page.page_path">
                      <td class="px-3 py-2 text-fg">{{ page.page_path }}</td>
                      <td class="px-3 py-2 text-fg-muted">
                        {{ formatVital('LCP', page.lcp_p75) }}
                      </td>
                      <td class="px-3 py-2 text-fg-muted">
                        {{ formatVital('CLS', page.cls_p75) }}
                      </td>
                      <td class="px-3 py-2 text-fg-muted">
                        {{ formatVital('INP', page.inp_p75) }}
                      </td>
                      <td class="px-3 py-2 text-fg-muted">{{ page.count }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </details>
          </template>
        </Card>
      </div>

      <div
        v-if="current === 'activity'"
        class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5"
      >
        <Popup embedded :visible="true" @update:visible="showActivityLogPopup = $event">
      <div class="mb-4 flex items-center justify-between">
        <h3 class="text-xl font-bold">Activity Log</h3>
        <div class="flex items-center space-x-2">
          <select
            v-model="logFilter"
            class="rounded-md border p-1 text-sm"
            @change="fetchActivityLogs(1)"
          >
            <option value="all">All Actions</option>
            <option value="login">Login</option>
            <!-- Add other filter options as needed -->
          </select>
          <input
            type="text"
            v-model="logSearch"
            placeholder="Search..."
            class="rounded-md border p-1 text-sm"
            @input="onSearchInput"
          />
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-center">
          <thead class="bg-blue-500 text-white">
            <tr>
              <th class="border border-gray-700 px-4 py-2">ID</th>
              <th class="border border-gray-700 px-4 py-2">User</th>
              <th class="border border-gray-700 px-4 py-2">Action</th>
              <th class="border border-gray-700 px-4 py-2">Email</th>
              <th class="border border-gray-700 px-4 py-2">IP Address</th>
              <th class="border border-gray-700 px-4 py-2">Date/Time</th>
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="logsLoading" :rows="3" :cols="6" />
            <tr
              v-for="activity in activityLogs"
              v-show="!logsLoading"
              :key="activity.id"
              class="overflow-y-auto"
            >
              <td class="border border-gray-700 px-4 py-2">{{ activity.id }}</td>
              <td class="border border-gray-700 px-4 py-2">
                {{ activity.user || 'N/A' }}
              </td>
              <td class="border border-gray-700 px-4 py-2 capitalize">
                {{ activity.action }}
              </td>
              <td class="border border-gray-700 px-4 py-2">
                {{ activity.details?.email || 'N/A' }}
              </td>
              <td class="border border-gray-700 px-4 py-2">
                {{ activity.ip_address }}
              </td>
              <td class="border border-gray-700 px-4 py-2">
                {{ formatDateTime(activity.timestamp) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="mt-4 flex items-center justify-between">
        <div>Showing {{ activityLogs.length }} records</div>
        <div class="flex items-center space-x-4">
          <button
            @click="fetchActivityLogs(currentPage - 1)"
            :disabled="currentPage === 1"
            class="cursor-pointer rounded-lg bg-blue-600 p-1.5 text-white disabled:opacity-50"
          >
            Prev
          </button>
          <span>Page {{ currentPage }} of {{ totalPages }}</span>
          <button
            @click="fetchActivityLogs(currentPage + 1)"
            :disabled="currentPage === totalPages"
            class="cursor-pointer rounded-lg bg-blue-600 p-1.5 text-white disabled:opacity-50"
          >
            Next
          </button>
        </div>
      </div>
        </Popup>
      </div>

      <div
        v-if="current === 'users'"
        class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5"
      >
        <Popup embedded :visible="true" @update:visible="showUserMngtPopup = $event">
      <h3 class="mb-4 flex justify-center text-2xl font-bold">User Account Management</h3>
      <div class="flex justify-end">
        <button
          class="w-2/12 cursor-pointer rounded-lg bg-blue-600 p-1.5 text-white"
          @click="openCreateUserPopup()"
        >
          Create User
        </button>
      </div>
      <div>
        <h3 class="mb-4 text-lg font-bold">Existing Users</h3>
        <table class="w-full text-center">
          <thead class="bg-blue-500 text-white">
            <tr class="">
              <th class="border border-gray-700 px-4 py-2">Name</th>
              <th class="border border-gray-700 px-4 py-2">Email</th>
              <th class="border border-gray-700 px-4 py-2">Department</th>
              <th class="border border-gray-700 px-4 py-2">Role</th>
              <th class="border border-gray-700 px-4 py-2">Status</th>
              <th class="border border-gray-700 px-4 py-2">Action</th>
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="usersLoading" :rows="4" :cols="6" />
            <tr
              v-for="(user, index) in users"
              v-show="!usersLoading"
              :key="index"
              class="border border-gray-700 text-center"
            >
              <td class="border border-gray-700 px-4 py-2">{{ user.full_name }}</td>
              <td class="border border-gray-700 px-4 py-2">{{ user.email }}</td>
              <td class="border border-gray-700 px-4 py-2">{{ user.department }}</td>
              <td class="border border-gray-700 px-4 py-2">{{ user.role }}</td>
              <td class="border border-gray-700 px-4 py-2">
                {{ user.account_status ? 'Active' : 'Inactive' }}
              </td>
              <td class="flex justify-center gap-2 border-gray-700 px-4 py-2">
                <button
                  @click="openEditUserPopup(user)"
                  class="cursor-pointer rounded-lg bg-yellow-500 p-2 text-white"
                >
                  Edit
                </button>
                <button
                  @click="deleteUser(user.id)"
                  class="cursor-pointer rounded-lg bg-red-600 p-2 text-white"
                >
                  Delete
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
        </Popup>
      </div>

      <!-- Create User Popup -->
    <Popup :visible="showUserCrtPopup" @update:visible="showUserCrtPopup = $event">
      <h3 class="mb-4 flex justify-center text-2xl font-bold">Create New User</h3>
      <div>
        <form @submit.prevent="submitUserForm" class="space-y-4">
          <div class="flex flex-col">
            <label for="name" class="text-sm font-bold">Full Name</label>
            <input
              type="text"
              id="name"
              v-model="userForm.full_name"
              placeholder="Enter full name"
              class="rounded-md border p-2"
              required
            />
          </div>
          <div class="flex flex-col">
            <label for="email" class="text-sm font-bold">Email</label>
            <input
              type="email"
              id="email"
              v-model="userForm.email"
              placeholder="Enter email"
              class="rounded-md border p-2"
              required
              pattern="^[a-zA-Z][\w.-]*@[a-zA-Z]+\.[a-zA-Z]{2,}$
"
            />
          </div>
          <div class="flex flex-col">
            <label for="contact" class="text-sm font-bold">Contact Number</label>
            <input
              type="number"
              id="contact"
              v-model="userForm.contact_number"
              placeholder="Enter contact number"
              class="rounded-md border p-2"
              required
            />
          </div>
          <div class="flex flex-col">
            <label for="department" class="text-sm font-bold">Department</label>
            <input
              type="text"
              id="department"
              v-model="userForm.department"
              placeholder="Enter department"
              class="rounded-md border p-2"
              required
            />
          </div>
          <div class="flex flex-col">
            <label for="role" class="text-sm font-bold">Role</label>
            <select id="role" v-model="userForm.role" class="rounded-md border p-2" required>
              <option value="admin">Admin</option>
              <option value="production_planner">Production Planner</option>
              <option value="production_manager" selected>Production Manager</option>
              <option value="quality_control_manager">Quality Control Manager</option>
              <option value="quality_control_inspector">Quality Control Inspector</option>
              <option value="supervisor">Supervisor</option>
              <option value="operator" selected>Operator</option>
            </select>
          </div>
          <div class="flex flex-col">
            <label for="status" class="text-sm font-bold">Status</label>
            <select
              id="status"
              v-model="userForm.account_status"
              class="rounded-md border p-2"
              required
            >
              <option :value="true">Active</option>
              <option :value="false">Inactive</option>
            </select>
          </div>
          <div class="flex flex-col">
            <label for="password" class="text-sm font-bold">Password</label>
            <div class="relative">
              <input
                :type="showPassword ? 'text' : 'password'"
                id="password"
                v-model="userForm.password"
                placeholder="Enter password"
                class="w-full rounded-md border p-2"
                :required="!editingUserId"
              />
              <button
                type="button"
                @click="togglePasswordVisibility"
                class="absolute top-2 right-2 text-sm text-blue-600 hover:underline"
              >
                {{ showPassword ? 'Hide' : 'Show' }}
              </button>
            </div>
          </div>
          <div class="flex justify-end gap-4">
            <button type="submit" class="cursor-pointer rounded-lg bg-blue-600 p-2 text-white">
              {{ editingUserId ? 'Update User' : 'Create User' }}
            </button>
          </div>
        </form>
      </div>
    </Popup>

      <div
        v-if="current === 'backup'"
        class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5"
      >
        <Popup embedded :visible="true" @update:visible="showBackupPopup = $event">
      <h3 class="mb-6 text-center text-2xl font-bold">Backup Management</h3>

      <button
        @click="createBackup"
        :disabled="loading"
        class="mb-4 w-full rounded-lg bg-green-600 p-2 text-white disabled:opacity-50"
      >
        {{ loading ? 'Creating...' : 'Create New Backup' }}
      </button>

      <div class="max-h-96 overflow-y-auto">
        <table class="w-full text-center">
          <thead class="bg-blue-500 text-white">
            <tr>
              <th class="border border-gray-700 px-4 py-2">ID</th>
              <th class="border border-gray-700 px-4 py-2">Created At</th>
              <th class="border border-gray-700 px-4 py-2">Name of the file</th>
              <th class="border border-gray-700 px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            <SkeletonRows v-if="backupLoading" :rows="3" :cols="4" />
            <tr v-for="backup in backups" v-show="!backupLoading" :key="backup.id">
              <td class="border border-gray-700 px-4 py-2">{{ backup.id }}</td>
              <td class="border border-gray-700 px-4 py-2">
                {{ formatDateTime(backup.created_at) }}
              </td>
              <td class="border border-gray-700 px-4 py-2 text-lg">
                {{ `fpms_backup_${backup.id}.sql` }}
              </td>
              <td class="space-x-2 border border-gray-700 px-4 py-2">
                <button
                  @click="downloadBackup(backup.id)"
                  class="rounded-lg bg-blue-600 px-3 py-1 text-white"
                >
                  Download
                </button>
                <button
                  @click="restoreBackup(backup.id)"
                  class="rounded-lg bg-yellow-600 px-3 py-1 text-white"
                >
                  Restore
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
        </Popup>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useAxios } from '@vueuse/integrations/useAxios'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { useUserStore } from '@/stores/user'
import { adminApiUrl } from '@/api'
import PageHeader from '@/layouts/PageHeader.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import Card from '@/ui/Card.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import type { TabItem } from '@/ui/tabs'
import { RefreshCw } from '@lucide/vue'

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

// Types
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
    // Add other possible detail fields here
  }
  ip_address: string
  timestamp: string
}

interface Backup {
  id: number
  name: string
  created_at: string
  status: string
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

// Store
const userStore = useUserStore()

// State
// Add this with your other ref declarations
const healthMetrics = ref({
  cpu_usage: 0,
  memory_usage: 0,
  disk_usage: 0,
  disk_space: 0,
  response_time: 0,
  timestamp: '',
})
const healthLoading = ref(false)

const healthRows = computed(() => [
  {
    label: 'CPU usage',
    value: `${healthMetrics.value.cpu_usage ?? 0}%`,
    danger: healthMetrics.value.cpu_usage > 80,
  },
  {
    label: 'Memory usage',
    value: `${healthMetrics.value.memory_usage ?? 0}%`,
    danger: healthMetrics.value.memory_usage > 85,
  },
  {
    label: 'Disk usage',
    value: `${healthMetrics.value.disk_usage ?? 0}%`,
    danger: healthMetrics.value.disk_usage > 90,
  },
  {
    label: 'Disk space',
    value: `${healthMetrics.value.disk_space ?? 0} GB available`,
    danger: false,
  },
  {
    label: 'Response time',
    value: `${healthMetrics.value.response_time ?? 0} ms`,
    danger: healthMetrics.value.response_time > 100,
  },
])

const healthTone = computed<'success' | 'warning' | 'neutral'>(() => {
  if (healthRows.value.some((row) => row.danger)) return 'warning'
  return healthMetrics.value.timestamp ? 'success' : 'neutral'
})

const healthLabel = computed(() => {
  if (healthLoading.value) return 'Refreshing'
  if (healthRows.value.some((row) => row.danger)) return 'Needs attention'
  return healthMetrics.value.timestamp ? 'Healthy' : 'No data'
})
const rumSummary = ref<RumSummary>({
  window_days: 7,
  sample_count: 0,
  metrics: [],
  pages: [],
})
const rumLoading = ref(false)
const showActivityLogPopup = ref(false)
const showUserMngtPopup = ref(false)
const showUserCrtPopup = ref(false)
// const showBackupPopup = ref(false)

const backups = ref<any[]>([])
const loading = ref(false)
const showBackupPopup = ref(false)
const backupLoading = ref(false) // Define the missing variable

const users = ref<User[]>([])
const usersLoading = ref(false)
const activityLogs = ref<ActivityLog[]>([])
const logsLoading = ref(false)
// const backups = ref<Backup[]>([])
const selectedBackupFile = ref<File | null>(null)

const currentPage = ref(1)
const totalPages = ref(1)

const editingUserId = ref<number | null>(null)
const userForm = ref({
  full_name: '',
  email: '',
  contact_number: '',
  department: '',
  account_status: true,
  role: '',
  password: '',
})

const showPassword = ref(false)

const togglePasswordVisibility = () => {
  showPassword.value = !showPassword.value
}

// API Configuration
const baseURL = adminApiUrl

// Formatting functions
const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleDateString()
}

const formatTime = (dateString: string) => {
  return new Date(dateString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

const formatDateTime = (dateString: string) => {
  return new Date(dateString).toLocaleString()
}

// API Functions
const fetchUsers = async () => {
  usersLoading.value = true
  try {
    const { data } = await useAxios(`${baseURL}/users/`, { method: 'GET' })
    users.value = data.value || []
  } finally {
    usersLoading.value = false
  }
}

const ACTIVITY_LOG_PAGE_SIZE = 3

const fetchActivityLogs = async (page = 1) => {
  logsLoading.value = true
  try {
    const params: any = {
      page: page,
      page_size: ACTIVITY_LOG_PAGE_SIZE,
    }

    if (logFilter.value !== 'all') {
      params.action = logFilter.value
    }

    if (logSearch.value) {
      params.search = logSearch.value
    }

    const { data } = await useAxios(`${baseURL}/activity-logs/`, {
      params: params,
    })

    if (data.value) {
      activityLogs.value = data.value.results || data.value
      currentPage.value = page
      if (data.value.count) {
        totalPages.value = Math.max(
          1,
          Math.ceil(data.value.count / ACTIVITY_LOG_PAGE_SIZE),
        )
      }
    }
  } catch (err) {
    console.error('Failed to fetch activity logs:', err)
  } finally {
    logsLoading.value = false
  }
}
// const fetchBackups = async () => {
//   const { data } = await useAxios(`${baseURL}/backups/`, { method: 'GET' })
//   backups.value = data.value || []
// }

const submitUserForm = async () => {
  if (editingUserId.value) {
    await updateUser()
  } else {
    await createUser()
  }
}

const createUser = async () => {
  const { error } = await useAxios(`${baseURL}/users/`, {
    method: 'POST',
    data: userForm.value,
  })

  if (!error.value) {
    await fetchUsers()
    showUserCrtPopup.value = false
    resetUserForm()
  }
}

const updateUser = async () => {
  if (!editingUserId.value) return

  const { error } = await useAxios(`${baseURL}/users/${editingUserId.value}/`, {
    method: 'PUT',
    data: userForm.value,
  })

  if (!error.value) {
    await fetchUsers()
    showUserCrtPopup.value = false
    resetUserForm()
  }
}

const deleteUser = async (userId: number) => {
  if (confirm('Are you sure you want to delete this user?')) {
    const index = users.value.findIndex((user) => user.id === userId)
    if (index === -1) return
    const removed = users.value[index]
    users.value.splice(index, 1) // optimistic removal

    const { error } = await useAxios(`${baseURL}/users/${userId}/`, {
      method: 'DELETE',
    })

    if (error.value) {
      users.value.splice(index, 0, removed) // rollback on failure
    }
  }
}

// const createBackup = async () => {
//   const { error } = await useAxios(`${baseURL}/backups/`, {
//     method: 'POST',
//   })

//   if (!error.value) {
//     await fetchBackups()
//   }
// }

// const downloadBackup = async (backupName: string) => {
//   const { data } = await useAxios(`${baseURL}/backups/${backupName}/download/`, {
//     method: 'GET',
//     responseType: 'blob',
//   })

//   if (data.value) {
//     const url = window.URL.createObjectURL(new Blob([data.value]))
//     const link = document.createElement('a')
//     link.href = url
//     link.setAttribute('download', backupName)
//     document.body.appendChild(link)
//     link.click()
//     document.body.removeChild(link)
//   }
// }

const handleFileUpload = (event: Event) => {
  const input = event.target as HTMLInputElement
  if (input.files && input.files[0]) {
    selectedBackupFile.value = input.files[0]
  }
}

// const restoreBackup = async () => {
//   if (!selectedBackupFile.value) return

//   const formData = new FormData()
//   formData.append('file', selectedBackupFile.value)

//   const { error } = await useAxios(`${baseURL}/backups/restore/`, {
//     method: 'POST',
//     data: formData,
//     headers: {
//       'Content-Type': 'multipart/form-data',
//     },
//   })

const fetchBackups = async () => {
  try {
    backupLoading.value = true
    const { data } = await useAxios(`${baseURL}/backups/`, {
      method: 'GET',
    })
    backups.value = data.value || []
  } catch (err) {
    console.error('Failed to fetch backups:', err)
  } finally {
    backupLoading.value = false
  }
}

const waitForJob = async (jobId: number, attempts = 40) => {
  for (let attempt = 0; attempt < attempts; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 1500))
    const { data, error } = await useAxios(`${baseURL}/jobs/${jobId}/`, { method: 'GET' })
    if (error.value) throw error.value
    const job = data.value
    if (job?.status === 'succeeded' || job?.status === 'failed') return job
  }
  throw new Error('Backup is still running. Start `manage.py run_worker` and try again.')
}

const createBackup = async () => {
  try {
    backupLoading.value = true
    const { data, error } = await useAxios(`${baseURL}/backups/enqueue_backup/`, {
      method: 'POST',
    })
    if (error.value) throw error.value
    if (!data.value?.id) throw new Error('The server did not return a job id.')

    let job = data.value
    if (job.status !== 'succeeded' && job.status !== 'failed') {
      job = await waitForJob(job.id)
    }

    if (job.status === 'succeeded') {
      alert(
        `Backup created successfully!\nFile: ${job.result?.file_path || job.result?.filename || 'backup'}`,
      )
      await fetchBackups()
    } else {
      alert(`Backup failed: ${job.error || 'unknown error'}`)
    }
  } catch (err) {
    console.error('Backup creation failed:', err)
    alert('Failed to create backup. Please check console for details.')
  } finally {
    backupLoading.value = false
  }
}

const downloadBackup = async (backup_Id: number) => {
  try {
    backupLoading.value = true
    const { data } = await useAxios(`${baseURL}/backups/${backup_Id}/download/`, {
      method: 'GET',
      responseType: 'blob',
    })

    if (data.value) {
      const url = window.URL.createObjectURL(new Blob([data.value]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `fpms_backup_${backup_Id}.sql`)
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    }
  } catch (err) {
    console.error('Download failed:', err)
    alert('Failed to download backup. Please check console for details.')
  } finally {
    backupLoading.value = false
  }
}

const restoreBackup = async (backup_Id: number) => {
  if (!confirm('WARNING: This will overwrite current data. Are you sure?')) {
    return
  }

  try {
    backupLoading.value = true
    const { data } = await useAxios(`${baseURL}/backups/${backup_Id}/restore/`, {
      method: 'POST',
    })

    if (data.value?.status === 'success') {
      alert('Database restored successfully!')
    }
  } catch (err) {
    console.error('Restore failed:', err)
    alert('Failed to restore backup. Please check console for details.')
  } finally {
    backupLoading.value = false
  }
}
const fetchHealthMetrics = async () => {
  try {
    healthLoading.value = true
    const { data } = await useAxios(`${baseURL}/health-metrics/current/`)

    if (data.value) {
      healthMetrics.value = data.value
    }
  } catch (err) {
    console.error('Failed to fetch health metrics:', err)
  } finally {
    healthLoading.value = false
  }
}
// Helper functions
const RUM_THRESHOLDS: Record<string, [number, number]> = {
  LCP: [2500, 4000],
  CLS: [0.1, 0.25],
  INP: [200, 500],
  FCP: [1800, 3000],
  TTFB: [800, 1800],
}
const RUM_CARD_METRICS = ['LCP', 'CLS', 'INP']

const formatVital = (name: string, value: number | null | undefined) => {
  if (value === null || value === undefined) return '—'
  return name === 'CLS' ? value.toFixed(3) : `${Math.round(value)} ms`
}

const rumRating = (name: string, value: number) => {
  const [good, poor] = RUM_THRESHOLDS[name] ?? [0, 0]
  if (value <= good) return 'text-green-700'
  if (value <= poor) return 'text-yellow-600'
  return 'text-red-500'
}

const rumCards = computed(() =>
  RUM_CARD_METRICS.map((name) => {
    const metric = rumSummary.value.metrics.find((item) => item.name === name)
    return {
      name,
      value: metric && metric.count ? formatVital(name, metric.p75) : '—',
      color:
        metric && metric.count ? rumRating(name, metric.p75) : 'text-gray-500',
    }
  }),
)

const fetchRumSummary = async () => {
  try {
    rumLoading.value = true
    const { data } = await useAxios(`${baseURL}/rum/summary/?days=7`)
    if (data.value) rumSummary.value = data.value
  } catch (err) {
    console.error('Failed to load RUM summary:', err)
  } finally {
    rumLoading.value = false
  }
}
const ROLE_KEY_BY_LABEL: Record<string, string> = {
  Admin: 'admin',
  Supervisor: 'supervisor',
  Operator: 'operator',
  'Production Planner': 'production_planner',
  'Production Manager': 'production_manager',
  'Quality Control Manager': 'quality_control_manager',
  'Quality Control Inspector': 'quality_control_inspector',
}

const resetUserForm = () => {
  userForm.value = {
    full_name: '',
    email: '',
    contact_number: '',
    department: '',
    role: '',
    account_status: true,
    password: '',
  }
  editingUserId.value = null
}

const openCreateUserPopup = () => {
  resetUserForm()
  showUserCrtPopup.value = true
}

const openEditUserPopup = (user: User) => {
  userForm.value = {
    full_name: user.full_name,
    email: user.email,
    contact_number: user.contact_number,
    department: user.department,
    role: ROLE_KEY_BY_LABEL[user.role] ?? user.role,
    account_status: user.account_status,
    password: '',
  }
  editingUserId.value = user.id
  showUserCrtPopup.value = true
}

// Initialize data
onMounted(() => {
  fetchUsers()
  fetchActivityLogs()
  // fetchBackups()
  // fetchBackups()
  fetchBackups()
  fetchHealthMetrics()
  fetchRumSummary()
})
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
</script>

<style>
button {
  cursor: pointer;
}
button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>
