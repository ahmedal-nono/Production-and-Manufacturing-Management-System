<template>
  <header
    class="sticky top-0 z-30 flex h-16 items-center gap-1 border-b border-line bg-surface/85 px-2.5 backdrop-blur-md sm:gap-2 sm:px-4 lg:px-6"
  >
    <IconButton label="Open navigation" class="lg:hidden" @click="$emit('toggle-sidebar')">
      <Menu class="size-5" aria-hidden="true" />
    </IconButton>

    <div class="min-w-0 flex-1">
      <p v-if="groupLabel" class="hidden truncate text-xs text-fg-subtle sm:block">
        {{ groupLabel }}
      </p>
      <h1 class="truncate text-[15px] leading-tight font-semibold text-fg sm:text-base">
        {{ pageTitle }}
      </h1>
    </div>

    <IconButton
      :label="isDark ? 'Switch to light theme' : 'Switch to dark theme'"
      @click="toggleTheme"
    >
      <Sun v-if="isDark" class="size-5" aria-hidden="true" />
      <Moon v-else class="size-5" aria-hidden="true" />
    </IconButton>

    <UserActions />
  </header>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Menu, Moon, Sun } from '@lucide/vue'
import IconButton from '@/ui/IconButton.vue'
import UserActions from '@/components/UserActions.vue'
import { useTheme } from '@/composables/useTheme'

defineEmits<{ 'toggle-sidebar': [] }>()

const route = useRoute()
const { isDark, toggleTheme } = useTheme()

const pageTitle = computed(() => route.meta.title || 'FPMS')
const groupLabel = computed(() => route.meta.nav?.group ?? '')
</script>
