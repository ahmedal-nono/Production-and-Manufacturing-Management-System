import { defineStore } from 'pinia'
import axios from 'axios'
import { baseApiUrl } from '@/api'

export const MACHINES_URL = `${baseApiUrl}/workcentre/machines/`
export const STAGES_URL = `${baseApiUrl}/stages/`
export const WORK_CENTERS_URL = `${baseApiUrl}/workcentre/workcenters/`

export interface MachineRow {
  id: number
  code: string
  name: string
  name_ar?: string
  work_center: number
  work_center_name?: string
  category: string
  automation_level: string
  protocol: string
  heartbeat_timeout_s?: number
  last_heartbeat_at?: string | null
  open_downtime_count?: number
  is_active: boolean
  updated_at?: string
}

export interface MachineDetail extends MachineRow {
  integration_key?: string | null
  service_user?: number | null
  heartbeat_timeout_s: number
  max_events_per_minute: number
  quality_gate_required: boolean
  countersign_quality: boolean
  supervisor_approval_required: boolean
  notes?: string
  level_history_count?: number
}

export interface MachineLevelChange {
  id: number
  machine: number
  from_level: string
  to_level: string
  changed_by?: number | null
  changed_by_name?: string | null
  reason: string
  changed_at: string
}

export interface MachineState {
  id: number
  code: string
  name: string
  automation_level: string
  level_label: string
  is_integrated: boolean
  can_control_stage: boolean
  can_settle_quality: boolean
  heartbeat_timeout_s: number
  last_level_change: {
    from_level: string
    to_level: string
    changed_at: string
    changed_by?: string | null
    reason: string
  } | null
  stages: { id: number; name: string; workflow: string }[]
}

export const useMachinesStore = defineStore('machines', {
  state: () => ({
    selected: null as MachineRow | null,
  }),
  actions: {
    async setLevel(id: number, level: string, reason: string) {
      const { data } = await axios.post(`${MACHINES_URL}${id}/set_level/`, {
        level,
        reason,
      })
      return data
    },
    async fetchHistory(id: number): Promise<MachineLevelChange[]> {
      const { data } = await axios.get(`${MACHINES_URL}${id}/history/`)
      return data
    },
    async fetchState(id: number): Promise<MachineState> {
      const { data } = await axios.get(`${MACHINES_URL}${id}/state/`)
      return data
    },
    async bindStages(id: number, stageIds: number[]) {
      const { data } = await axios.post(`${MACHINES_URL}${id}/bind_stages/`, {
        stage_ids: stageIds,
      })
      return data
    },
  },
})
