import { defineStore } from 'pinia'
import axios from 'axios'
import notificationStore from '@/stores/notificationStore'
import { baseApiUrl } from '@/api'
import { translate } from '@/i18n'

export interface Rework {
  id: string
  workOrder: string
  product: string
  productAr: string
  defectLevel: 'Critical' | 'Major' | 'Minor'
  defectType: string
  defectTypeAr: string
  affectedComponent: string
  affectedComponentAr: string
  description: string
  descriptionAr: string
  assignedTo: string | null
  dueDate: string
  status: 'Open' | 'Completed'
}

interface ReworkState {
  reworks: Rework[]
  loading: boolean
  error: string
}

const API_URL = `${baseApiUrl}/rework-requests/`

const SEVERITY_LABELS: Record<string, Rework['defectLevel']> = {
  critical: 'Critical',
  major: 'Major',
  minor: 'Minor',
}

const fromApi = (item: any): Rework => ({
  id: String(item.id),
  workOrder: item.workorder_id != null ? `WO-${item.workorder_id}` : '',
  product: item.product_name || '',
  productAr: item.product_name_ar || '',
  defectLevel: SEVERITY_LABELS[String(item.severity).toLowerCase()] || 'Minor',
  defectType: item.defect_type || '',
  defectTypeAr: item.defect_type_ar || '',
  affectedComponent: item.affected_component || '',
  affectedComponentAr: item.affected_component_ar || '',
  description: item.description || '',
  descriptionAr: item.description_ar || '',
  assignedTo: null,
  dueDate: String(item.updated_at || item.created_at || '').split('T')[0],
  status: item.status === 'pending' ? 'Open' : 'Completed',
})

const toApiStatus = (status: Rework['status']): string =>
  status === 'Open' ? 'pending' : 'approved'

export const useReworkStore = defineStore('rework', {
  state: (): ReworkState => ({
    reworks: [],
    loading: false,
    error: '',
  }),
  actions: {
    async fetchReworks() {
      this.loading = true
      this.error = ''
      try {
        const { data } = await axios.get(API_URL)
        this.reworks = (Array.isArray(data) ? data : []).map(fromApi)
      } catch (error) {
        this.error = translate('rework.loadFailed')
        console.error('Failed to fetch reworks:', error)
        throw error
      } finally {
        this.loading = false
      }
    },
    async deleteRework(id: string) {
      // The backend has no delete endpoint for reworks; they follow inspections.
      this.reworks = this.reworks.filter((rework) => rework.id !== id)
    },
    async updateRework(id: string, updates: Partial<Rework>) {
      const index = this.reworks.findIndex((rework) => rework.id === id)
      if (index < 0) {
        console.error(`Rework with ID ${id} not found`)
        return
      }
      const previous = this.reworks[index]
      // Apply the change immediately so the UI responds instantly.
      this.reworks[index] = { ...previous, ...updates }
      if (updates.status) {
        try {
          await axios.patch(`${API_URL}${id}/`, { status: toApiStatus(updates.status) })
        } catch (error) {
          // Roll back to the previous state when the server rejects the change.
          this.reworks[index] = previous
          notificationStore.addNotification(
            translate('notifications.reworkUpdateFailed'),
            'error',
            'manager',
          )
          console.error('Failed to update rework status:', error)
          throw error
        }
      }
      notificationStore.addNotification(
        translate('notifications.reworkUpdated'),
        'success',
        'manager',
      )
    },
    async saveFromQualityInspection() {
      // Rework requests are created server-side when an inspection decision is
      // "rework"; just refresh the list so the new request shows up.
      try {
        await this.fetchReworks()
        notificationStore.addNotification(
          translate('notifications.reworkSaved'),
          'success',
          'manager',
        )
      } catch (error) {
        notificationStore.addNotification(
          translate('notifications.reworkSaveFailed'),
          'error',
          'manager',
        )
        console.error('Failed to save rework from Quality Inspection:', error)
      }
    },
  },
  getters: {
    getReworkById: (state) => (id: string) =>
      state.reworks.find((rework) => rework.id === id),
    getReworkByWorkOrder: (state) => (workOrder: string) =>
      state.reworks.find((rework) => rework.workOrder === workOrder),
  },
  persist: true,
})
