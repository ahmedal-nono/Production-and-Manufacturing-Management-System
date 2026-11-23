<template>
  <!-- Mobile scrim -->
  <Transition name="scrim">
    <div
      v-if="open"
      class="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-[1px] lg:hidden"
      aria-hidden="true"
      @click="close"
    />
  </Transition>

  <aside
    :class="[
      'fixed inset-y-0 start-0 z-50 flex w-[264px] flex-col bg-rail text-rail-fg',
      'transition-transform duration-200 lg:translate-x-0 rtl:lg:translate-x-0',
      open ? 'translate-x-0 shadow-pop' : '-translate-x-full rtl:translate-x-full',
    ]"
    :aria-label="t('nav.mainNavigation')"
  >
    <!-- Brand -->
    <div class="flex h-16 shrink-0 items-center gap-3 border-b border-white/10 px-4">
      <img
        src="@/assets/FPMS.webp"
        alt=""
        class="size-9 shrink-0 rounded-lg bg-white/10 object-contain p-1"
      />
      <div class="min-w-0 flex-1">
        <p class="text-[15px] leading-tight font-semibold text-white">FPMS</p>
        <p class="truncate text-xs text-rail-muted">{{ t('app.tagline') }}</p>
      </div>
      <IconButton :label="t('nav.closeNavigation')" variant="rail" size="sm" class="lg:hidden" @click="close">
        <X class="size-5" aria-hidden="true" />
      </IconButton>
    </div>

    <!-- Navigation -->
    <nav class="min-h-0 flex-1 overflow-y-auto px-3 py-4">
      <div v-for="group in groups" :key="group.label" class="mb-5 last:mb-0">
        <p class="mb-1.5 px-3 text-xs font-semibold tracking-wider text-rail-muted uppercase">
          {{ t(group.label) }}
        </p>
        <ul class="space-y-1">
          <li v-for="item in group.items" :key="item.name">
            <RouterLink
              :to="{ name: item.name }"
              class="nav-link"
              exact-active-class="is-active"
              @click="close"
            >
              <component :is="navIcon(item.icon)" class="size-[18px] shrink-0" aria-hidden="true" />
              <span class="truncate">{{ t(item.label) }}</span>
            </RouterLink>
          </li>
        </ul>
      </div>
    </nav>

    <!-- Signed-in user -->
    <div class="shrink-0 border-t border-white/10 p-3">
      <div class="flex items-center gap-2.5 rounded-control px-1 py-1.5">
        <Avatar :name="displayName" :src="avatarUrl" size="sm" />
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-medium text-white">{{ displayName }}</p>
          <p class="truncate text-xs text-rail-muted">{{ user?.role ? roleLabel(user.role) : t('common.unknown') }}</p>
        </div>
        <IconButton :label="t('nav.signOut')" variant="rail" size="sm" @click="logout">
          <LogOut class="size-[18px]" aria-hidden="true" />
        </IconButton>
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { LogOut, X } from '@lucide/vue'
import Avatar from '@/ui/Avatar.vue'
import IconButton from '@/ui/IconButton.vue'
import { navIcon } from '@/ui/icons'
import { groupNavItems, navItemsForRole } from '@/router/navigation'
import { useUserStore } from '@/stores/user'
import { roleLabel } from '@/i18n/helpers'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const { t } = useI18n()
const user = computed(() => userStore.user)
const displayName = computed(() => user.value?.full_name || user.value?.email || t('nav.signedInAs'))
const avatarUrl = computed(() => userStore.profilePicUrl)
const groups = computed(() => groupNavItems(navItemsForRole(user.value?.role)))

function close() {
  emit('close')
}

function logout() {
  userStore.logout()
  close()
  router.push({ name: 'login' })
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && props.open) close()
}

watch(
  () => route.fullPath,
  () => close(),
)

watch(
  () => props.open,
  (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
  },
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<style scoped>
.scrim-enter-active,
.scrim-leave-active {
  transition: opacity 180ms ease;
}

.scrim-enter-from,
.scrim-leave-to {
  opacity: 0;
}

.nav-link {
  position: relative;
  display: flex;
  min-height: 44px;
  align-items: center;
  gap: 0.75rem;
  border-radius: var(--radius-control);
  padding: 0 0.75rem;
  font-size: 0.875rem;
  font-weight: 500;
  color: color-mix(in srgb, var(--rail-fg) 80%, transparent);
  transition:
    background-color 150ms ease,
    color 150ms ease;
}

.nav-link:hover {
  background: var(--rail-hover);
  color: #fff;
}

.nav-link.is-active {
  background: var(--rail-active);
  color: #fff;
}

.nav-link.is-active::before {
  content: '';
  position: absolute;
  top: 50%;
  inset-inline-start: 0;
  height: 20px;
  width: 3px;
  transform: translateY(-50%);
  border-start-end-radius: 4px;
  border-end-end-radius: 4px;
  background: var(--accent);
}
</style>


