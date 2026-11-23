<template>
  <div class="relative grid min-h-dvh lg:grid-cols-[1.05fr_1fr]">
    <div class="absolute top-3 end-3 z-10 flex items-center gap-2">
      <LanguageSwitcher />
      <IconButton
        :label="isDark ? t('topbar.switchToLight') : t('topbar.switchToDark')"
        variant="outline"
        @click="toggleTheme"
      >
        <Sun v-if="isDark" class="size-5" aria-hidden="true" />
        <Moon v-else class="size-5" aria-hidden="true" />
      </IconButton>
    </div>

    <!-- Brand panel -->
    <aside class="relative hidden overflow-hidden bg-rail px-10 py-12 lg:flex lg:flex-col">
      <div class="surface-grid pointer-events-none absolute inset-0 opacity-70" aria-hidden="true" />
      <div
        class="pointer-events-none absolute -top-32 -end-24 size-96 rounded-full bg-accent/10 blur-3xl"
        aria-hidden="true"
      />

      <div class="relative flex items-center gap-3">
        <img
          src="@/assets/FPMS.webp"
          alt=""
          class="size-10 rounded-lg bg-white/10 object-contain p-1"
        />
        <div>
          <p class="text-lg leading-tight font-semibold text-white">FPMS</p>
          <p class="text-xs text-rail-muted">{{ t('auth.brandLine') }}</p>
        </div>
      </div>

      <div class="relative my-auto max-w-md py-12">
        <p class="text-xs font-semibold tracking-[0.18em] text-rail-accent uppercase">
          {{ t('auth.eyebrow') }}
        </p>
        <h1 class="mt-3 text-3xl leading-tight font-semibold text-white xl:text-4xl">
          {{ t('auth.headline') }}
        </h1>
        <p class="mt-4 text-sm leading-relaxed text-rail-fg/70">
          {{ t('auth.description') }}
        </p>

        <ul class="mt-8 space-y-3">
          <li
            v-for="feature in features"
            :key="feature.label"
            class="flex items-center gap-3 text-sm text-rail-fg/85"
          >
            <span class="grid size-9 shrink-0 place-items-center rounded-control bg-white/5 text-rail-accent">
              <component :is="feature.icon" class="size-4" aria-hidden="true" />
            </span>
            {{ feature.label }}
          </li>
        </ul>
      </div>

      <p class="relative text-xs text-rail-muted">
        {{ t('auth.footer', { year: new Date().getFullYear() }) }}
      </p>
    </aside>

    <!-- Form -->
    <main class="flex flex-col justify-center px-4 py-10 sm:px-8 lg:px-12">
      <div class="mx-auto w-full max-w-sm">
        <div class="mb-8 flex items-center gap-3 lg:hidden">
          <img
            src="@/assets/FPMS.webp"
            alt=""
            class="size-10 rounded-lg bg-surface-muted object-contain p-1"
          />
          <div>
            <p class="text-lg leading-tight font-semibold text-fg">FPMS</p>
            <p class="text-xs text-fg-subtle">{{ t('auth.brandLine') }}</p>
          </div>
        </div>

        <h1 class="text-2xl font-semibold tracking-tight text-fg">{{ t('auth.title') }}</h1>
        <p class="mt-1 text-sm text-fg-muted">{{ t('auth.continueHint') }}</p>

        <form class="mt-7 space-y-4" @submit.prevent="handleLogin">
          <Input
            id="email"
            v-model="loginForm.email"
            type="email"
            :label="t('auth.email')"
            :placeholder="t('auth.emailPlaceholder')"
            autocomplete="username"
            inputmode="email"
            dir="ltr"
            required
          >
            <template #prefix><Mail class="size-4" aria-hidden="true" /></template>
          </Input>

          <Input
            id="password"
            v-model="loginForm.password"
            :type="showPassword ? 'text' : 'password'"
            :label="t('auth.password')"
            :placeholder="t('auth.passwordPlaceholder')"
            autocomplete="current-password"
            dir="ltr"
            required
          >
            <template #prefix><Lock class="size-4" aria-hidden="true" /></template>
            <template #suffix>
              <button
                type="button"
                class="grid size-11 place-items-center rounded-control text-fg-subtle transition-colors hover:text-fg"
                :aria-label="showPassword ? t('auth.hidePassword') : t('auth.showPassword')"
                @click="showPassword = !showPassword"
              >
                <EyeOff v-if="showPassword" class="size-4" aria-hidden="true" />
                <Eye v-else class="size-4" aria-hidden="true" />
              </button>
            </template>
          </Input>

          <div
            v-if="errorMessage"
            role="alert"
            class="flex items-start gap-2 rounded-control border border-danger/25 bg-danger-soft p-3 text-sm text-danger"
          >
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span>{{ errorMessage }}</span>
          </div>

          <Button type="submit" size="lg" block :loading="loading">
            {{ loading ? t('auth.signingIn') : t('auth.signIn') }}
          </Button>
        </form>

        <p class="mt-6 text-xs leading-relaxed text-fg-subtle">
          {{ t('auth.adminNote') }}
        </p>
      </div>
    </main>
  </div>
</template>

<script lang="ts" setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import {
  ChartColumn,
  CircleAlert,
  Eye,
  EyeOff,
  Factory,
  Lock,
  Mail,
  Moon,
  ShieldCheck,
  Sun,
  Workflow,
} from '@lucide/vue'
import { baseApiUrl } from '@/api'
import { useUserStore, type UserType } from '@/stores/user'
import { homeRouteName } from '@/router/access'
import { useTheme } from '@/composables/useTheme'
import { applyLocale, useLocale } from '@/composables/useLocale'
import { isLocale } from '@/i18n'
import Button from '@/ui/Button.vue'
import IconButton from '@/ui/IconButton.vue'
import Input from '@/ui/Input.vue'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const { t } = useI18n()
const { applyUserPreference } = useLocale()

const features = computed(() => [
  { label: t('auth.features.workcenters'), icon: Factory },
  { label: t('auth.features.production'), icon: Workflow },
  { label: t('auth.features.quality'), icon: ShieldCheck },
  { label: t('auth.features.reports'), icon: ChartColumn },
])

const loginForm = reactive({
  email: '',
  password: '',
})

const loading = ref(false)
const errorMessage = ref('')
const showPassword = ref(false)

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const { isDark, toggleTheme } = useTheme()

const handleLogin = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await axios.post<{
      user: UserType
      access: string
      refresh: string
    }>(`${baseApiUrl}/admin/users/login/`, loginForm)

    userStore.setUser(data.user, data.access, data.refresh)
    if (isLocale(data.user.preferred_language)) {
      applyLocale(data.user.preferred_language)
    } else {
      applyUserPreference()
    }

    const redirect = route.query.redirect
    if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
      await router.push(redirect)
      return
    }
    await router.push({ name: homeRouteName(data.user.role) })
  } catch (error: any) {
    const status = error?.response?.status
    if (status === 401 || status === 400) {
      errorMessage.value = t('auth.invalidCredentials')
    } else if (status === 403) {
      errorMessage.value = t('auth.accountDisabled')
    } else {
      errorMessage.value = t('auth.loginFailedDetail')
    }
  } finally {
    loading.value = false
  }
}
</script>
