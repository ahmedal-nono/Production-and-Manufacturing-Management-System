<template>
  <div class="flex items-center gap-0.5 sm:gap-1">
    <!-- Notifications -->
    <IconButton label="Notifications" @click="openNotifications">
      <Bell class="size-5" aria-hidden="true" />
      <span
        v-if="notificationStore.unreadCount"
        class="absolute -top-0.5 -right-0.5 grid min-w-4 place-items-center rounded-full bg-danger px-1 text-xs leading-4 font-semibold text-white"
      >
        {{ notificationStore.unreadCount > 9 ? '9+' : notificationStore.unreadCount }}
      </span>
    </IconButton>

    <!-- Account menu -->
    <div ref="menuRef" class="relative">
      <button
        ref="triggerRef"
        type="button"
        class="flex min-h-11 cursor-pointer items-center gap-2 rounded-control px-1.5 transition-colors hover:bg-surface-muted"
        aria-haspopup="menu"
        :aria-expanded="menuOpen"
        @click="menuOpen = !menuOpen"
      >
        <Avatar :name="displayName" :src="avatarUrl" size="sm" />
        <span class="hidden text-left xl:block">
          <span class="block max-w-[150px] truncate text-sm font-medium text-fg">
            {{ displayName }}
          </span>
          <span class="block max-w-[150px] truncate text-xs text-fg-subtle">
            {{ user?.role || 'Member' }}
          </span>
        </span>
        <ChevronDown
          class="hidden size-4 shrink-0 text-fg-subtle transition-transform xl:block"
          :class="{ 'rotate-180': menuOpen }"
          aria-hidden="true"
        />
      </button>

      <Transition name="menu">
        <div
          v-if="menuOpen"
          role="menu"
          aria-label="Account menu"
          class="absolute right-0 z-40 mt-2 w-64 origin-top-right rounded-card border border-line bg-surface p-1.5 shadow-pop"
        >
          <div class="mb-1 border-b border-line px-3 py-2">
            <p class="truncate text-sm font-semibold text-fg">{{ displayName }}</p>
            <p class="truncate text-xs text-fg-subtle">{{ user?.email }}</p>
          </div>

          <button
            v-for="item in menuItems"
            :key="item.label"
            type="button"
            role="menuitem"
            class="flex min-h-11 w-full cursor-pointer items-center gap-2.5 rounded-control px-3 text-sm text-fg transition-colors hover:bg-surface-muted"
            @click="runMenuItem(item)"
          >
            <component :is="item.icon" class="size-4 shrink-0 text-fg-muted" aria-hidden="true" />
            {{ item.label }}
          </button>

          <div class="my-1 border-t border-line" />

          <button
            type="button"
            role="menuitem"
            class="flex min-h-11 w-full cursor-pointer items-center gap-2.5 rounded-control px-3 text-sm font-medium text-danger transition-colors hover:bg-danger-soft"
            @click="logout"
          >
            <LogOut class="size-4 shrink-0" aria-hidden="true" />
            Sign out
          </button>
        </div>
      </Transition>
    </div>

    <!-- Notifications dialog -->
    <Popup modern v-model:visible="showNotifications" title="Notifications" size="md">
      <div v-if="notificationStore.state.loading" class="space-y-3">
        <Skeleton variant="block" height="h-20" />
        <Skeleton variant="block" height="h-20" />
        <Skeleton variant="block" height="h-20" />
      </div>

      <p v-else-if="notificationStore.state.error" class="text-sm text-danger">
        {{ notificationStore.state.error }}
      </p>

      <div v-else-if="!notificationStore.notifications.length" class="py-10 text-center">
        <Bell class="mx-auto size-8 text-fg-subtle" aria-hidden="true" />
        <p class="mt-3 text-sm font-medium text-fg">You're all caught up</p>
        <p class="mt-1 text-sm text-fg-muted">New notifications will appear here.</p>
      </div>

      <div v-else class="space-y-3">
        <NotificationCard
          v-for="noti in notificationStore.notifications"
          :key="noti.id"
          :is-read="noti.isRead"
          :time="noti.time"
          :title="noti.title"
          :body="noti.body"
          :id="noti.id"
          @mark-as-read="notificationStore.markAsRead(noti.id)"
        />
      </div>
    </Popup>

    <!-- Profile picture dialog -->
    <Popup modern v-model:visible="showProfile" title="Profile settings" size="sm">
      <div class="flex flex-col items-center gap-4">
        <Avatar
          :name="displayName"
          :src="uploadedImage || avatarUrl"
          size="xl"
          class="ring-4 ring-surface-muted"
        />

        <input
          ref="fileInput"
          type="file"
          accept="image/*"
          class="sr-only"
          @change="handleImageUpload"
        />

        <div class="flex w-full flex-col gap-2 sm:flex-row">
          <Button variant="secondary" block @click="triggerFileInput">
            <template #icon><ImagePlus class="size-4" aria-hidden="true" /></template>
            Choose image
          </Button>
          <Button
            block
            :disabled="!uploadedImage"
            :loading="isUpdatingProfile"
            @click="updateProfilePicture"
          >
            Save image
          </Button>
        </div>

        <p v-if="profileMessage" class="w-full text-sm text-success" role="status">
          {{ profileMessage }}
        </p>
        <p v-if="profileError" class="w-full text-sm text-danger" role="alert">
          {{ profileError }}
        </p>

        <p class="w-full text-xs text-fg-subtle">
          JPG or PNG. A square image of at least 256px looks best.
        </p>
      </div>
    </Popup>

    <!-- Password dialog -->
    <Popup modern v-model:visible="showPassword" title="Change password" size="sm">
      <form class="space-y-4" @submit.prevent="changePassword">
        <Input
          id="current-password"
          v-model="currentPassword"
          type="password"
          label="Current password"
          autocomplete="current-password"
          placeholder="Enter current password"
          required
        />
        <Input
          id="new-password"
          v-model="newPassword"
          type="password"
          label="New password"
          hint="At least 8 characters."
          autocomplete="new-password"
          placeholder="Enter new password"
          :minlength="8"
          required
        />
        <Input
          id="confirm-password"
          v-model="confirmPassword"
          type="password"
          label="Confirm new password"
          autocomplete="new-password"
          placeholder="Repeat new password"
          :minlength="8"
          required
          :error="passwordError"
        />

        <Button type="submit" block :loading="isChangingPassword">Update password</Button>

        <p v-if="passwordSuccess" class="text-sm text-success" role="status">{{ passwordSuccess }}</p>
        <p v-if="passwordApiError" class="text-sm text-danger" role="alert">
          {{ passwordApiError }}
        </p>
      </form>
    </Popup>

    <!-- Security question dialog -->
    <Popup modern v-model:visible="showSecurity" title="Security question" size="sm">
      <form class="space-y-4" @submit.prevent="updateSecurityQuestion">
        <div>
          <label for="security-question" class="mb-1.5 block text-sm font-medium text-fg">
            Security question
          </label>
          <select
            id="security-question"
            v-model="selectedSecurityQuestion"
            class="h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-sm text-fg shadow-xs focus:border-accent focus:ring-2 focus:ring-accent/25 focus:outline-none"
          >
            <option value="" disabled>Select a security question</option>
            <option value="pet">What's your pet's name?</option>
            <option value="city">What city were you born in?</option>
            <option value="mother_maiden">Mother's maiden name?</option>
            <option value="school">First school name?</option>
          </select>
        </div>

        <Input
          id="security-answer"
          v-model="securityAnswer"
          label="Answer"
          placeholder="Enter your answer"
        />

        <Button
          type="submit"
          block
          :disabled="!selectedSecurityQuestion || !securityAnswer"
          :loading="isUpdatingSecurity"
        >
          Save security question
        </Button>

        <p v-if="securityMessage" class="text-sm text-success" role="status">
          {{ securityMessage }}
        </p>
        <p v-if="securityError" class="text-sm text-danger" role="alert">{{ securityError }}</p>
      </form>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, type Component } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import {
  Bell,
  ChevronDown,
  ImagePlus,
  KeyRound,
  LogOut,
  ShieldQuestion,
  UserRound,
} from '@lucide/vue'
import Popup from '@/components/popup.vue'
import NotificationCard from '@/components/NotificationCard.vue'
import Avatar from '@/ui/Avatar.vue'
import Button from '@/ui/Button.vue'
import IconButton from '@/ui/IconButton.vue'
import Input from '@/ui/Input.vue'
import Skeleton from '@/ui/Skeleton.vue'
import { useUserStore } from '@/stores/user'
import notificationStore from '@/stores/notificationStore'
import { apiOrigin } from '@/api'

interface ProfileData {
  profile_pic: string | null
  security_question: string | null
  security_answer: string | null
}

interface MenuItem {
  label: string
  icon: Component
  action: () => void
}

const userStore = useUserStore()
const router = useRouter()

const user = computed(() => userStore.user)
const userId = computed(() => user.value?.id)
const displayName = computed(() => userStore.displayName)
const avatarUrl = computed(() => userStore.profilePicUrl)

const menuRef = ref<HTMLElement | null>(null)
const triggerRef = ref<HTMLButtonElement | null>(null)
const menuOpen = ref(false)

/* ------------------------------------------------------------------ */
/* Modal visibility                                                    */
/* ------------------------------------------------------------------ */
const showNotifications = ref(false)
const showProfile = ref(false)
const showPassword = ref(false)
const showSecurity = ref(false)

const menuItems: MenuItem[] = [
  { label: 'Profile picture', icon: UserRound, action: () => (showProfile.value = true) },
  { label: 'Change password', icon: KeyRound, action: () => (showPassword.value = true) },
  { label: 'Security question', icon: ShieldQuestion, action: () => (showSecurity.value = true) },
]

function runMenuItem(item: MenuItem) {
  menuOpen.value = false
  item.action()
}

function openNotifications() {
  showNotifications.value = true
  if (userId.value) notificationStore.fetchServerNotifications(userId.value)
}

/* ------------------------------------------------------------------ */
/* Click outside / escape for the account menu                         */
/* ------------------------------------------------------------------ */
function onPointerDown(event: PointerEvent) {
  if (!menuOpen.value) return
  const target = event.target as Node
  if (menuRef.value?.contains(target)) return
  menuOpen.value = false
}

function onMenuKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && menuOpen.value) {
    menuOpen.value = false
    triggerRef.value?.focus()
  }
}

/* ------------------------------------------------------------------ */
/* Profile picture                                                     */
/* ------------------------------------------------------------------ */
const fileInput = ref<HTMLInputElement | null>(null)
const uploadedImage = ref<string | null>(null)
const selectedFile = ref<File | null>(null)
const isUpdatingProfile = ref(false)
const profileMessage = ref('')
const profileError = ref('')

function triggerFileInput() {
  fileInput.value?.click()
}

function handleImageUpload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  selectedFile.value = file
  const reader = new FileReader()
  reader.onload = (e) => {
    uploadedImage.value = (e.target?.result as string) || null
  }
  reader.readAsDataURL(file)
}

async function updateProfilePicture() {
  if (!selectedFile.value || !userId.value) return

  isUpdatingProfile.value = true
  profileError.value = ''
  profileMessage.value = ''

  const formData = new FormData()
  formData.append('profile_pic', selectedFile.value)

  try {
    const response = await axios.put(`${apiOrigin}/profile/${userId.value}/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        Authorization: `Bearer ${userStore.access}`,
      },
    })

    userStore.setProfilePic(response.data.profile_pic)
    uploadedImage.value = null
    selectedFile.value = null
    if (fileInput.value) fileInput.value.value = ''

    profileMessage.value = 'Profile picture updated successfully.'
    setTimeout(() => (profileMessage.value = ''), 4000)
  } catch (error) {
    console.error('Error updating profile picture:', error)
    profileError.value = 'Failed to update profile picture.'
    setTimeout(() => (profileError.value = ''), 4000)
  } finally {
    isUpdatingProfile.value = false
  }
}

/* ------------------------------------------------------------------ */
/* Password                                                            */
/* ------------------------------------------------------------------ */
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const passwordError = ref('')
const passwordApiError = ref('')
const passwordSuccess = ref('')
const isChangingPassword = ref(false)

async function changePassword() {
  passwordError.value = ''
  passwordApiError.value = ''
  passwordSuccess.value = ''

  if (!userId.value) {
    passwordApiError.value = 'You must be signed in to change your password.'
    return
  }
  if (!currentPassword.value) {
    passwordError.value = 'Current password is required.'
    return
  }
  if (!newPassword.value) {
    passwordError.value = 'New password is required.'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    passwordError.value = 'New passwords do not match.'
    return
  }
  if (newPassword.value.length < 8) {
    passwordError.value = 'Password must be at least 8 characters.'
    return
  }

  isChangingPassword.value = true
  try {
    await axios.post(
      `${apiOrigin}/change-password/${userId.value}/`,
      {
        old_password: currentPassword.value,
        new_password: newPassword.value,
      },
      {
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${userStore.access}`,
        },
      },
    )

    passwordSuccess.value = 'Password changed successfully.'
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    setTimeout(() => (passwordSuccess.value = ''), 4000)
  } catch (error: any) {
    console.error('Error changing password:', error)
    if (error.response?.data?.old_password) {
      passwordError.value = error.response.data.old_password.join(' ')
    } else if (error.response?.data?.new_password) {
      passwordError.value = error.response.data.new_password.join(' ')
    } else {
      passwordApiError.value = error.response?.data?.detail || 'Failed to change password.'
    }
  } finally {
    isChangingPassword.value = false
  }
}

/* ------------------------------------------------------------------ */
/* Security question                                                   */
/* ------------------------------------------------------------------ */
const selectedSecurityQuestion = ref('')
const securityAnswer = ref('')
const isUpdatingSecurity = ref(false)
const securityMessage = ref('')
const securityError = ref('')

async function updateSecurityQuestion() {
  if (!selectedSecurityQuestion.value || !securityAnswer.value || !userId.value) return

  isUpdatingSecurity.value = true
  securityError.value = ''
  securityMessage.value = ''

  try {
    await axios.put(
      `${apiOrigin}/profile/${userId.value}/`,
      {
        security_question: selectedSecurityQuestion.value,
        security_answer: securityAnswer.value,
      },
      {
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${userStore.access}`,
        },
      },
    )
    securityMessage.value = 'Security question updated successfully.'
    setTimeout(() => (securityMessage.value = ''), 4000)
  } catch (error) {
    console.error('Error updating security question:', error)
    securityError.value = 'Failed to update security question.'
    setTimeout(() => (securityError.value = ''), 4000)
  } finally {
    isUpdatingSecurity.value = false
  }
}

/* ------------------------------------------------------------------ */
/* Profile data + logout                                               */
/* ------------------------------------------------------------------ */
async function fetchProfileData() {
  if (!userId.value) return
  try {
    const response = await axios.get<ProfileData>(`${apiOrigin}/profile/${userId.value}/`, {
      headers: { Authorization: `Bearer ${userStore.access}` },
    })
    userStore.setProfilePic(response.data.profile_pic)
    selectedSecurityQuestion.value = response.data.security_question || ''
    securityAnswer.value = response.data.security_answer || ''
  } catch (error) {
    console.error('Error fetching profile data:', error)
  }
}

function logout() {
  menuOpen.value = false
  userStore.logout()
  router.push({ name: 'login' })
}

onMounted(() => {
  window.addEventListener('pointerdown', onPointerDown)
  window.addEventListener('keydown', onMenuKeydown)
  fetchProfileData()
})

onBeforeUnmount(() => {
  window.removeEventListener('pointerdown', onPointerDown)
  window.removeEventListener('keydown', onMenuKeydown)
})
</script>

<style scoped>
.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 140ms ease,
    transform 140ms ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.98);
}
</style>
