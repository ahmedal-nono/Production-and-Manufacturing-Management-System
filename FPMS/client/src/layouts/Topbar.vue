<template>
  <header
    class="sticky top-0 z-30 flex h-16 items-center gap-1 border-b border-line bg-surface/85 px-2.5 backdrop-blur-md sm:gap-2 sm:px-4 lg:px-6"
  >
    <IconButton
      :label="t('nav.openNavigation')"
      class="lg:hidden"
      @click="$emit('toggle-sidebar')"
    >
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

    <LanguageSwitcher />

    <IconButton
      :label="isDark ? t('topbar.switchToLight') : t('topbar.switchToDark')"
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
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { Menu, Moon, Sun } from '@lucide/vue'
import IconButton from '@/ui/IconButton.vue'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'
import UserActions from '@/components/UserActions.vue'
import { useTheme } from '@/composables/useTheme'
import { useBranding } from '@/composables/useBranding'

defineEmits<{ 'toggle-sidebar': [] }>()

const { t } = useI18n()
const route = useRoute()
const { isDark, toggleTheme } = useTheme()
const { name: brandName } = useBranding()

const pageTitle = computed(() => (route.meta.title ? t(route.meta.title) : brandName.value))
const groupLabel = computed(() => (route.meta.nav?.group ? t(route.meta.nav.group) : ''))
</script>
