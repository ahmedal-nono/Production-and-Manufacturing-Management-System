<template>
  <div class="surface-grid flex min-h-dvh items-center justify-center px-4 py-16">
    <div class="w-full max-w-md rounded-card border border-line bg-surface p-6 text-center shadow-raised sm:p-8">
      <p class="text-xs font-semibold tracking-[0.2em] text-accent uppercase">
        {{ t('common.error') }} 404
      </p>
      <p class="mt-3 font-mono text-6xl font-bold tracking-tight text-fg">404</p>
      <h1 class="mt-4 text-xl font-semibold text-fg">{{ t('errors.pageNotFound') }}</h1>
      <p class="mt-2 text-sm text-fg-muted">
        {{ t('errors.pageNotFoundHint') }}
      </p>

      <div class="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-center">
        <Button v-if="isAuthenticated" @click="goHome">
          <template #icon><Home class="size-4" aria-hidden="true" /></template>
          {{ t('errors.backToDashboard') }}
        </Button>
        <Button v-else @click="goLogin">
          <template #icon><LogIn class="size-4" aria-hidden="true" /></template>
          {{ t('auth.signIn') }}
        </Button>
        <Button variant="secondary" @click="goBack">
          <template #icon>
            <ArrowLeft class="size-4 rtl:-scale-x-100" aria-hidden="true" />
          </template>
          {{ t('actions.back') }}
        </Button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { ArrowLeft, Home, LogIn } from '@lucide/vue'
import Button from '@/ui/Button.vue'
import { useUserStore } from '@/stores/user'
import { homeRouteName } from '@/router/access'

const { t } = useI18n()
const router = useRouter()
const userStore = useUserStore()
const isAuthenticated = userStore.isAuthenticated

function goHome() {
  router.push({ name: homeRouteName(userStore.user?.role) })
}

function goLogin() {
  router.push({ name: 'login' })
}

function goBack() {
  if (window.history.length > 1) router.back()
  else if (userStore.isAuthenticated) goHome()
  else goLogin()
}
</script>
