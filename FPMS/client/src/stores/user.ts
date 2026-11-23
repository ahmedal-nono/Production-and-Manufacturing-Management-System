import { defineStore } from 'pinia'
import { apiOrigin } from '@/api'

export interface UserType {
  id: string
  full_name: string
  email: string
  contact_number: string
  account_status: boolean
  department: string
  role: string
  /** Machine-readable role key returned by the API (e.g. production_manager). */
  role_key?: string | null
  preferred_language?: 'ar' | 'en'
}

interface UserState {
  user: UserType | null
  access: string | null
  refresh: string | null
  /** Path returned by the API (e.g. /media/profiles/x.webp), shared by avatar consumers. */
  profilePic: string | null
}

export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    user: null,
    access: null,
    refresh: null,
    profilePic: null,
  }),
  actions: {
    setUser(user: UserType, access: string, refresh: string) {
      this.user = user
      this.access = access
      this.refresh = refresh
      this.profilePic = null
    },
    setProfilePic(path: string | null) {
      this.profilePic = path
    },
    logout() {
      this.user = null
      this.access = null
      this.refresh = null
      this.profilePic = null
    },
  },
  getters: {
    isAuthenticated: (state) => {
      return !!state.user && !!state.access
    },
    profilePicUrl: (state) => {
      return state.profilePic ? `${apiOrigin}${state.profilePic}` : null
    },
    displayName: (state) => {
      return state.user?.full_name || state.user?.email || 'Signed in'
    },
  },
  persist: true,
})
