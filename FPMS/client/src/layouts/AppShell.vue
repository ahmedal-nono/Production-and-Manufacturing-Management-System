<template>
  <div class="min-h-dvh bg-canvas">
    <a
      href="#main-content"
      class="fixed top-2 start-2 z-[110] -translate-y-24 rounded-control bg-accent px-4 py-2.5 text-sm font-semibold text-accent-fg shadow-raised transition-transform duration-150 focus:translate-y-0"
    >
      {{ t('app.skipToContent') }}
    </a>

    <Sidebar :open="sidebarOpen" @close="sidebarOpen = false" />

    <div class="flex min-h-dvh flex-col lg:ps-[264px]">
      <Topbar @toggle-sidebar="sidebarOpen = true" />

      <main
        id="main-content"
        tabindex="-1"
        class="mx-auto w-full max-w-[1440px] flex-1 px-3 py-4 outline-none sm:px-5 sm:py-6 lg:px-8"
      >
        <slot />
      </main>
    </div>

    <ToastHost />
    <ConfirmHost />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import Sidebar from './Sidebar.vue'
import Topbar from './Topbar.vue'
import ToastHost from '@/ui/ToastHost.vue'
import ConfirmHost from '@/ui/ConfirmHost.vue'

const { t } = useI18n()
const sidebarOpen = ref(false)
</script>

