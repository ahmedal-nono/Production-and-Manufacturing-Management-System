<template>
  <AuthLayout v-if="isAuthLayout">
    <RouterView />
  </AuthLayout>

  <AppShell v-else>
    <RouterView v-slot="{ Component }">
      <Transition name="page" mode="out-in">
        <component :is="Component" :key="route.fullPath" />
      </Transition>
    </RouterView>
  </AppShell>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppShell from '@/layouts/AppShell.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { useLocale } from '@/composables/useLocale'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const isAuthLayout = computed(() => route.meta.layout === 'auth')

// A returning session should use the language saved on the profile, not whatever
// the previous user of this browser picked.
const { applyUserPreference } = useLocale()
if (useUserStore().isAuthenticated) applyUserPreference()
</script>

<style>
.page-enter-active,
.page-leave-active {
  transition:
    opacity 140ms ease,
    transform 140ms ease;
}

.page-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.page-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .page-enter-active,
  .page-leave-active {
    transition: none;
  }
}
</style>
