import { reactive, computed } from 'vue'
import axios from 'axios'
import { notificationsUrl } from '@/api'
import { hasMessage, translate } from '@/i18n'
import { formatDateTime, formatTime } from '@/composables/useFormatters'

type LocalNotification = {
  id: string
  title: string
  body: string
  type: 'success' | 'error' | 'info'
  role: string
  isRead: boolean
  time: string
}

type ServerNotification = {
  id: number
  message: string
  code?: string | null
  params?: Record<string, unknown> | null
  is_read: boolean
  created_at: string
  url: string | null
}

/**
 * Stored notifications carry a stable `code` plus parameters so the UI can show
 * them in the active language. Older rows without a code fall back to `message`.
 */
function notificationText(notification: ServerNotification): string {
  if (notification.code) {
    const key = `notifications.${notification.code}`
    if (hasMessage(key)) {
      return translate(key, notification.params ?? {})
    }
  }
  return notification.message
}

const API_BASE = `${notificationsUrl}/`

const state = reactive({
  local: [] as LocalNotification[],
  server: [] as ServerNotification[],
  loading: false,
  error: '',
})

// Call signature used across the stores:
// notificationStore.addNotification(message, type, role)
const addNotification = (
  message: string,
  type: 'success' | 'error' | 'info' = 'info',
  role = '',
): void => {
  state.local.unshift({
    id: `local-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    title: message,
    body: '',
    type,
    role,
    isRead: false,
    time: formatTime(new Date()),
  })
}

const fetchServerNotifications = async (userId: number | string): Promise<void> => {
  state.loading = true
  state.error = ''
  try {
    const { data } = await axios.get(`${API_BASE}?user=${userId}`)
    state.server = Array.isArray(data) ? data : []
  } catch {
    state.error = translate('notifications.loadFailed')
  } finally {
    state.loading = false
  }
}

const markAsRead = async (id: string | number): Promise<void> => {
  const serverItem = state.server.find((n) => String(n.id) === String(id))
  if (serverItem) {
    const wasRead = serverItem.is_read
    serverItem.is_read = true // optimistic update
    try {
      await axios.patch(`${API_BASE}${serverItem.id}/`, { is_read: true })
    } catch {
      serverItem.is_read = wasRead // rollback on failure
    }
    return
  }
  const localItem = state.local.find((n) => n.id === id)
  if (localItem) {
    localItem.isRead = true
  }
}

const notifications = computed(() => [
  ...state.server.map((n) => ({
    id: String(n.id),
    title: notificationText(n),
    body: n.url ?? '',
    type: 'info' as const,
    isRead: n.is_read,
    time: formatDateTime(n.created_at),
  })),
  ...state.local,
])

const unreadCount = computed(
  () => notifications.value.filter((n) => !n.isRead).length,
)

const clearLocal = (): void => {
  state.local = []
}

const notificationStore = {
  state,
  addNotification,
  fetchServerNotifications,
  markAsRead,
  get notifications() {
    return notifications.value
  },
  get unreadCount() {
    return unreadCount.value
  },
  clearLocal,
}

export default notificationStore
