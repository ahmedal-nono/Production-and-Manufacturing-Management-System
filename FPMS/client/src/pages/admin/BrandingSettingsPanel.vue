<template>
  <div class="min-w-0">
    <!-- Loading -->
    <div v-if="loading" class="grid gap-4 xl:grid-cols-[minmax(0,1fr)_340px]" aria-busy="true">
      <Card :title="t('administration.branding.identity.title')">
        <div class="space-y-4">
          <div class="h-16 animate-pulse rounded-control bg-surface-muted" />
          <div class="grid gap-4 sm:grid-cols-2">
            <div class="h-11 animate-pulse rounded-control bg-surface-muted" />
            <div class="h-11 animate-pulse rounded-control bg-surface-muted" />
          </div>
          <div class="h-24 animate-pulse rounded-card bg-surface-muted" />
        </div>
      </Card>
      <Card :title="t('administration.branding.preview.title')">
        <div class="h-48 animate-pulse rounded-card bg-surface-muted" />
      </Card>
    </div>

    <!-- Load failure -->
    <Card v-else-if="loadError" :title="t('administration.branding.loadFailedTitle')">
      <EmptyState
        :icon="ShieldAlert"
        :title="t('administration.branding.loadFailedTitle')"
        :description="t('administration.branding.loadFailedHint')"
      >
        <Button :loading="loading" @click="fetchBranding">
          {{ t('administration.branding.retry') }}
        </Button>
      </EmptyState>
    </Card>

    <!-- Editor -->
    <template v-else>
      <div class="grid gap-4 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div class="min-w-0 space-y-4">
          <!-- Identity -->
          <Card
            :title="t('administration.branding.identity.title')"
            :subtitle="t('administration.branding.identity.subtitle')"
          >
            <div
              class="flex flex-wrap items-center gap-3 rounded-control border border-line bg-surface-muted/60 p-3"
            >
              <span
                class="grid size-12 shrink-0 place-items-center overflow-hidden rounded-control border border-line bg-surface"
              >
                <img
                  v-if="displayLogo"
                  :src="displayLogo"
                  alt=""
                  class="size-full object-contain p-1"
                />
                <Building2 v-else class="size-5 text-fg-subtle" aria-hidden="true" />
              </span>
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">{{ draftName }}</p>
                <p class="truncate text-xs text-fg-muted">{{ t('app.tagline') }}</p>
              </div>
              <Badge tone="neutral" class="ms-auto">
                {{ t('administration.branding.identity.previewLabel') }}
              </Badge>
            </div>

            <div class="mt-4">
              <BilingualField
                v-model="form.company_name"
                v-model:ar="form.company_name_ar"
                :label="t('administration.branding.identity.companyName')"
                :hint="t('administration.branding.identity.nameHint')"
                :maxlength="120"
              />
            </div>

            <div
              class="mt-4 rounded-card border border-dashed p-3 transition-colors"
              :class="dragging ? 'border-accent bg-accent-soft/60' : 'border-line-strong bg-surface-muted/40'"
              @dragover.prevent="dragging = true"
              @dragleave.prevent="dragging = false"
              @drop.prevent="onDrop"
            >
              <div class="flex flex-wrap items-center gap-3">
                <div
                  class="grid size-16 shrink-0 place-items-center overflow-hidden rounded-control border border-line bg-surface"
                >
                  <img
                    v-if="displayLogo"
                    :src="displayLogo"
                    alt=""
                    class="size-full object-contain p-1"
                  />
                  <ImagePlus v-else class="size-6 text-fg-subtle" aria-hidden="true" />
                </div>

                <div class="min-w-0 flex-1">
                  <p class="text-sm font-medium text-fg">
                    {{ t('administration.branding.identity.logo') }}
                  </p>
                  <p class="text-xs text-fg-muted">
                    {{ t('administration.branding.identity.logoHint') }}
                  </p>
                  <p class="mt-0.5 text-xs text-fg-subtle">
                    {{ t('administration.branding.identity.logoLimits') }}
                  </p>
                </div>

                <div class="flex flex-wrap gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    :disabled="saving"
                    @click="fileInput?.click()"
                  >
                    <template #icon><UploadCloud class="size-4" aria-hidden="true" /></template>
                    {{
                      hasLogo
                        ? t('administration.branding.identity.replace')
                        : t('administration.branding.identity.upload')
                    }}
                  </Button>
                  <Button
                    v-if="hasLogo"
                    variant="ghost"
                    size="sm"
                    :disabled="saving"
                    @click="removeLogoNow"
                  >
                    <template #icon><Trash2 class="size-4" aria-hidden="true" /></template>
                    {{ t('administration.branding.identity.remove') }}
                  </Button>
                </div>
              </div>

              <input
                ref="fileInput"
                id="brand-logo"
                type="file"
                class="sr-only"
                accept=".png,.jpg,.jpeg,.webp,.svg,image/png,image/jpeg,image/webp,image/svg+xml"
                @change="onFileChange"
              />

              <p v-if="logoError" class="mt-2 flex items-start gap-1.5 text-sm text-danger" role="alert">
                <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{{ logoError }}</span>
              </p>
            </div>
          </Card>

          <!-- Colours -->
          <Card
            :title="t('administration.branding.colors.title')"
            :subtitle="t('administration.branding.colors.subtitle')"
          >
            <div class="space-y-5">
              <section
                v-for="mode in modes"
                :key="mode.key"
                class="rounded-card border border-line bg-surface-muted/30 p-3 sm:p-4"
                :aria-labelledby="`brand-colors-${mode.key}`"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <h3
                    :id="`brand-colors-${mode.key}`"
                    class="flex items-center gap-2 text-sm font-semibold text-fg"
                  >
                    <component :is="mode.icon" class="size-4 text-fg-subtle" aria-hidden="true" />
                    {{ mode.label }}
                  </h3>
                  <Badge tone="neutral">{{ mode.hint }}</Badge>
                </div>

                <div class="mt-3 grid gap-4 lg:grid-cols-2">
                  <ColorField
                    v-model="form[mode.primaryKey]"
                    :label="t('administration.branding.colors.primary')"
                    :palette="mode.primaryPalette"
                    :hint="t('administration.branding.colors.primaryHint')"
                    :error="fieldErrors[mode.primaryKey]"
                  >
                    <template #status>
                      <ContrastBadge :ratio="mode.primaryContrast" />
                    </template>
                  </ColorField>

                  <ColorField
                    v-model="form[mode.secondaryKey]"
                    :label="t('administration.branding.colors.secondary')"
                    :palette="mode.secondaryPalette"
                    :hint="t('administration.branding.colors.secondaryHint')"
                    :error="fieldErrors[mode.secondaryKey]"
                  >
                    <template #status>
                      <ContrastBadge :ratio="mode.secondaryContrast" />
                    </template>
                  </ColorField>
                </div>
              </section>

              <div
                v-if="hasLowContrast"
                class="flex items-start gap-2 rounded-control border border-warning/30 bg-warning-soft p-3 text-sm text-warning"
                role="status"
              >
                <ShieldAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <p>
                  <span class="font-semibold">{{ t('administration.branding.colors.warning') }}</span>
                  {{ t('administration.branding.colors.warningHint') }}
                </p>
              </div>

              <ul class="grid gap-2 text-sm text-fg-muted sm:grid-cols-2">
                <li class="flex items-start gap-2">
                  <CheckCircle2 class="mt-0.5 size-4 shrink-0 text-accent" aria-hidden="true" />
                  {{ t('administration.branding.scopePrimary') }}
                </li>
                <li class="flex items-start gap-2">
                  <CheckCircle2 class="mt-0.5 size-4 shrink-0 text-accent" aria-hidden="true" />
                  {{ t('administration.branding.scopeSecondary') }}
                </li>
              </ul>
            </div>
          </Card>
        </div>

        <!-- Live preview -->
        <aside class="min-w-0">
          <Card
            class="xl:sticky xl:top-20"
            :title="t('administration.branding.preview.title')"
            :subtitle="t('administration.branding.preview.subtitle')"
          >
            <div class="space-y-4">
              <div v-for="preview in previews" :key="preview.key">
                <p class="mb-1.5 text-xs font-medium text-fg-subtle">{{ preview.label }}</p>
                <div
                  class="overflow-hidden rounded-card border border-line"
                  :style="{ backgroundColor: preview.surface }"
                >
                  <div class="flex min-h-[132px]">
                    <div
                      class="flex w-[76px] shrink-0 flex-col gap-2 p-2"
                      :style="{ backgroundColor: preview.secondary }"
                    >
                      <div class="flex items-center gap-1.5">
                        <span
                          class="size-5 shrink-0 rounded"
                          :style="{ backgroundColor: preview.railAccent }"
                        />
                        <span
                          class="h-1.5 flex-1 rounded-full"
                          :style="{ backgroundColor: preview.railFg, opacity: 0.85 }"
                        />
                      </div>
                      <div
                        v-for="item in 3"
                        :key="item"
                        class="flex items-center gap-1 rounded px-1 py-1"
                        :style="item === 1 ? { backgroundColor: preview.secondary, filter: 'brightness(1.18)' } : {}"
                      >
                        <span
                          v-if="item === 1"
                          class="h-3 w-0.5 rounded-full"
                          :style="{ backgroundColor: preview.railAccent }"
                        />
                        <span
                          class="h-1.5 flex-1 rounded-full"
                          :style="{ backgroundColor: preview.railMuted, opacity: item === 1 ? 1 : 0.7 }"
                        />
                      </div>
                      <div class="mt-auto flex items-center gap-1.5">
                        <span
                          class="size-4 rounded-full"
                          :style="{ backgroundColor: preview.railMuted, opacity: 0.8 }"
                        />
                        <span
                          class="h-1.5 flex-1 rounded-full"
                          :style="{ backgroundColor: preview.railMuted, opacity: 0.6 }"
                        />
                      </div>
                    </div>

                    <div class="flex min-w-0 flex-1 flex-col gap-2 p-2.5">
                      <div class="flex items-center justify-between gap-2">
                        <span
                          class="text-[10px] font-semibold"
                          :style="{ color: preview.fg }"
                        >
                          {{ t('administration.branding.preview.pageTitle') }}
                        </span>
                        <span
                          class="h-2 w-2 rounded-full"
                          :style="{ backgroundColor: preview.primary }"
                        />
                      </div>
                      <div class="flex flex-wrap items-center gap-1.5">
                        <span
                          class="rounded px-2 py-1 text-[10px] font-semibold"
                          :style="{ backgroundColor: preview.primary, color: preview.accentFg }"
                        >
                          {{ t('administration.branding.preview.button') }}
                        </span>
                        <span
                          class="rounded-full px-2 py-0.5 text-[10px] font-medium"
                          :style="{ backgroundColor: preview.soft, color: preview.primary }"
                        >
                          {{ t('administration.branding.preview.badge') }}
                        </span>
                      </div>
                      <div class="mt-auto space-y-1.5">
                        <div
                          class="h-1.5 w-4/5 rounded-full"
                          :style="{ backgroundColor: preview.line }"
                        />
                        <div
                          class="h-1.5 w-3/5 rounded-full"
                          :style="{ backgroundColor: preview.line }"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <p class="text-xs leading-relaxed text-fg-subtle">
                {{ t('administration.branding.preview.note') }}
              </p>
            </div>
          </Card>
        </aside>
      </div>

      <!-- Actions -->
      <div
        class="mt-4 flex flex-col gap-3 rounded-card border border-line bg-surface p-3 shadow-card sm:p-4 lg:flex-row lg:items-center lg:justify-between"
      >
        <p class="text-sm text-fg-muted" aria-live="polite">
          {{ dirty ? t('administration.branding.unsaved') : t('administration.branding.savedState') }}
        </p>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:flex-wrap sm:justify-end">
          <Button variant="ghost" :disabled="!dirty || saving" @click="revert">
            <template #icon><Undo2 class="size-4" aria-hidden="true" /></template>
            {{ t('administration.branding.actions.revert') }}
          </Button>
          <Button variant="secondary" :disabled="saving" @click="resetToDefaults">
            <template #icon><RotateCcw class="size-4" aria-hidden="true" /></template>
            {{ t('administration.branding.actions.reset') }}
          </Button>
          <Button :loading="saving" :disabled="!dirty || saving" @click="persist">
            <template #icon><Save class="size-4" aria-hidden="true" /></template>
            {{ t('administration.branding.actions.save') }}
          </Button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import {
  Building2,
  CheckCircle2,
  CircleAlert,
  ImagePlus,
  Moon,
  RotateCcw,
  Save,
  ShieldAlert,
  Sun,
  Trash2,
  Undo2,
  UploadCloud,
} from '@lucide/vue'

import Badge from '@/ui/Badge.vue'
import BilingualField from '@/ui/BilingualField.vue'
import Button from '@/ui/Button.vue'
import Card from '@/ui/Card.vue'
import ColorField from '@/ui/ColorField.vue'
import ContrastBadge from '@/ui/ContrastBadge.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { adminApiUrl } from '@/api'
import { confirmAction } from '@/composables/useConfirm'
import { toast } from '@/composables/useToast'
import {
  commitBranding,
  previewBranding,
  restoreBranding,
} from '@/composables/useBranding'
import { syncDocumentTitle } from '@/router'
import {
  DEFAULT_BRANDING,
  contrastRatio,
  isHexColor,
  normalizeBranding,
  previewPalette,
  railForeground,
  resolveMediaUrl,
  type Branding,
  type BrandingDraft,
} from '@/branding'

const { t, locale } = useI18n()

const BRANDING_URL = `${adminApiUrl}/branding/`
const LOGO_URL = `${adminApiUrl}/branding/logo/`
const MAX_LOGO_BYTES = 2 * 1024 * 1024
const MIN_LOGO_SIDE = 64
const ALLOWED_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.webp', '.svg']

type ColorKey = 'light_primary' | 'light_secondary' | 'dark_primary' | 'dark_secondary'

const COLOR_KEYS: ColorKey[] = [
  'light_primary',
  'light_secondary',
  'dark_primary',
  'dark_secondary',
]

const LIGHT_PRIMARY_PALETTE = [
  '#c2410c',
  '#b45309',
  '#0f766e',
  '#0369a1',
  '#4338ca',
  '#a21caf',
  '#be123c',
  '#475569',
]
const LIGHT_SECONDARY_PALETTE = [
  '#1e293b',
  '#0f172a',
  '#1f2937',
  '#134e4a',
  '#1e3a8a',
  '#312e81',
  '#4c1d95',
  '#3f3f46',
]
const DARK_PRIMARY_PALETTE = [
  '#fb923c',
  '#fbbf24',
  '#34d399',
  '#38bdf8',
  '#818cf8',
  '#e879f9',
  '#fb7185',
  '#94a3b8',
]
const DARK_SECONDARY_PALETTE = [
  '#0a101c',
  '#0b1220',
  '#111827',
  '#042f2e',
  '#0c1a3a',
  '#1e1b4b',
  '#2e1065',
  '#18181b',
]

const form = reactive<BrandingDraft>({ ...DEFAULT_BRANDING })
const saved = ref<BrandingDraft>({ ...DEFAULT_BRANDING })
const savedLogo = ref<string | null>(null)

const loading = ref(true)
const saving = ref(false)
const loadError = ref(false)
const dragging = ref(false)
const logoError = ref('')
const fieldErrors = reactive<Partial<Record<ColorKey, string>>>({})

const fileInput = ref<HTMLInputElement | null>(null)
const logoFile = ref<File | null>(null)
const logoPreview = ref<string | null>(null)
const removeLogo = ref(false)

const draftName = computed(() => {
  const english = form.company_name.trim()
  const arabic = form.company_name_ar.trim()
  const primary = locale.value === 'ar' ? arabic : english
  const secondary = locale.value === 'ar' ? english : arabic
  return primary || secondary || DEFAULT_BRANDING.company_name
})

const hasLogo = computed(
  () => Boolean(logoPreview.value) || (!removeLogo.value && Boolean(savedLogo.value)),
)

const displayLogo = computed(() =>
  resolveMediaUrl(logoPreview.value ?? (removeLogo.value ? null : savedLogo.value)),
)

const dirty = computed(() => {
  const colorsChanged = COLOR_KEYS.some((key) => form[key] !== saved.value[key])
  return (
    colorsChanged ||
    form.company_name !== saved.value.company_name ||
    form.company_name_ar !== saved.value.company_name_ar ||
    Boolean(logoFile.value) ||
    removeLogo.value
  )
})

const invalidColors = computed(() => COLOR_KEYS.filter((key) => !isHexColor(form[key])))

const MODE_SURFACE = { light: '#ffffff', dark: '#111a2b' } as const

/**
 * The primary color is used for link and label text on the page surface, so it
 * is measured against that surface. (Button text picks its own readable color.)
 */
const lightPrimaryContrast = computed(() =>
  contrastRatio(form.light_primary, MODE_SURFACE.light),
)
const lightSecondaryContrast = computed(() =>
  contrastRatio(form.light_secondary, railForeground(form.light_secondary)),
)
const darkPrimaryContrast = computed(() =>
  contrastRatio(form.dark_primary, MODE_SURFACE.dark),
)
const darkSecondaryContrast = computed(() =>
  contrastRatio(form.dark_secondary, railForeground(form.dark_secondary)),
)

const hasLowContrast = computed(
  () =>
    [lightPrimaryContrast.value, lightSecondaryContrast.value].some((ratio) => ratio < 4.5) ||
    [darkPrimaryContrast.value, darkSecondaryContrast.value].some((ratio) => ratio < 4.5),
)

const modes = computed(() => [
  {
    key: 'light' as const,
    label: t('administration.branding.colors.light'),
    hint: t('administration.branding.colors.lightHint'),
    icon: Sun,
    primaryKey: 'light_primary' as const,
    secondaryKey: 'light_secondary' as const,
    primaryPalette: LIGHT_PRIMARY_PALETTE,
    secondaryPalette: LIGHT_SECONDARY_PALETTE,
    primaryContrast: lightPrimaryContrast.value,
    secondaryContrast: lightSecondaryContrast.value,
  },
  {
    key: 'dark' as const,
    label: t('administration.branding.colors.dark'),
    hint: t('administration.branding.colors.darkHint'),
    icon: Moon,
    primaryKey: 'dark_primary' as const,
    secondaryKey: 'dark_secondary' as const,
    primaryPalette: DARK_PRIMARY_PALETTE,
    secondaryPalette: DARK_SECONDARY_PALETTE,
    primaryContrast: darkPrimaryContrast.value,
    secondaryContrast: darkSecondaryContrast.value,
  },
])

const previews = computed(() => [
  {
    key: 'light',
    label: t('administration.branding.preview.light'),
    surface: '#ffffff',
    line: '#e2e8f0',
    fg: '#0f172a',
    ...previewPalette(form.light_primary, form.light_secondary, 'light'),
  },
  {
    key: 'dark',
    label: t('administration.branding.preview.dark'),
    surface: '#111a2b',
    line: '#1e293b',
    fg: '#e2e8f0',
    ...previewPalette(form.dark_primary, form.dark_secondary, 'dark'),
  },
])

function applySaved(next: Branding) {
  const draft: BrandingDraft = {
    company_name: next.company_name,
    company_name_ar: next.company_name_ar,
    light_primary: next.light_primary,
    light_secondary: next.light_secondary,
    dark_primary: next.dark_primary,
    dark_secondary: next.dark_secondary,
  }
  saved.value = { ...draft }
  savedLogo.value = next.logo
  Object.assign(form, draft)
  removeLogo.value = false
  clearFileSelection()
}

async function fetchBranding() {
  loading.value = true
  loadError.value = false
  try {
    const { data } = await axios.get(BRANDING_URL)
    applySaved(normalizeBranding(data))
  } catch (error) {
    console.error('Failed to load branding settings:', error)
    loadError.value = true
  } finally {
    loading.value = false
  }
}

function clearFileSelection() {
  if (logoPreview.value) URL.revokeObjectURL(logoPreview.value)
  logoPreview.value = null
  logoFile.value = null
  if (fileInput.value) fileInput.value.value = ''
}

function revokePreview() {
  if (logoPreview.value) {
    URL.revokeObjectURL(logoPreview.value)
    logoPreview.value = null
  }
}

function removeLogoNow() {
  if (logoFile.value) {
    clearFileSelection()
    return
  }
  removeLogo.value = true
}

function imageSize(file: File): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new window.Image()
    image.onload = () => {
      URL.revokeObjectURL(url)
      resolve({ width: image.naturalWidth, height: image.naturalHeight })
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('decode'))
    }
    image.src = url
  })
}

async function acceptFile(file: File) {
  logoError.value = ''
  const dot = file.name.lastIndexOf('.')
  const extension = dot >= 0 ? file.name.slice(dot).toLowerCase() : ''
  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    logoError.value = t('administration.branding.identity.errors.type')
    return
  }
  if (file.size > MAX_LOGO_BYTES) {
    logoError.value = t('administration.branding.identity.errors.size')
    return
  }
  if (extension !== '.svg') {
    try {
      const { width, height } = await imageSize(file)
      if (width < MIN_LOGO_SIDE || height < MIN_LOGO_SIDE) {
        logoError.value = t('administration.branding.identity.errors.dimensions', {
          size: `${MIN_LOGO_SIDE}×${MIN_LOGO_SIDE}`,
        })
        return
      }
    } catch {
      logoError.value = t('administration.branding.identity.errors.read')
      return
    }
  }

  clearFileSelection()
  logoFile.value = file
  logoPreview.value = URL.createObjectURL(file)
  removeLogo.value = false
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) void acceptFile(file)
}

function onDrop(event: DragEvent) {
  dragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) void acceptFile(file)
}

function revert() {
  const logo = savedLogo.value
  applySaved({
    ...saved.value,
    logo,
    version: 0,
  })
  restoreBranding()
  for (const key of COLOR_KEYS) delete fieldErrors[key]
  logoError.value = ''
}

function readServerErrors(error: unknown): string {
  const data = (error as { response?: { data?: unknown } })?.response?.data
  if (!data || typeof data !== 'object') return ''
  let detail = ''
  for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
    const message = Array.isArray(value) ? String(value[0]) : typeof value === 'string' ? value : ''
    if (!message) continue
    if (key === 'logo') {
      logoError.value = t('administration.branding.identity.errors.uploadFailed')
    } else if ((COLOR_KEYS as string[]).includes(key)) {
      fieldErrors[key as ColorKey] = t('administration.branding.colors.invalidHex')
    } else if (!detail) {
      detail = message
    }
  }
  return detail
}

async function persist(mode: 'save' | 'reset' = 'save') {
  if (invalidColors.value.length) {
    for (const key of invalidColors.value) {
      fieldErrors[key] = t('administration.branding.colors.invalidHex')
    }
    toast.error(
      t('administration.branding.toasts.saveFailed'),
      t('administration.branding.colors.invalidHex'),
    )
    return
  }

  saving.value = true
  for (const key of COLOR_KEYS) delete fieldErrors[key]
  logoError.value = ''

  try {
    const payload: BrandingDraft = {
      company_name: form.company_name.trim(),
      company_name_ar: form.company_name_ar.trim(),
      light_primary: form.light_primary.toLowerCase(),
      light_secondary: form.light_secondary.toLowerCase(),
      dark_primary: form.dark_primary.toLowerCase(),
      dark_secondary: form.dark_secondary.toLowerCase(),
    }

    let data: Branding
    if (logoFile.value) {
      const body = new FormData()
      for (const [key, value] of Object.entries(payload)) body.append(key, value)
      body.append('logo', logoFile.value)
      const response = await axios.patch(BRANDING_URL, body, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      data = normalizeBranding(response.data)
    } else {
      const response = await axios.patch(BRANDING_URL, payload)
      data = normalizeBranding(response.data)
    }

    if (removeLogo.value && !logoFile.value) {
      const response = await axios.delete(LOGO_URL)
      data = normalizeBranding(response.data)
    }

    commitBranding(data)
    applySaved(data)
    restoreBranding()
    syncDocumentTitle()
    toast.success(
      mode === 'reset'
        ? t('administration.branding.toasts.resetDone')
        : t('administration.branding.toasts.saved'),
      mode === 'reset'
        ? t('administration.branding.toasts.resetDoneHint')
        : t('administration.branding.toasts.savedHint'),
    )
  } catch (error) {
    console.error('Failed to save branding settings:', error)
    const detail = readServerErrors(error)
    toast.error(
      t('administration.branding.toasts.saveFailed'),
      detail || t('administration.branding.toasts.saveFailedHint'),
    )
  } finally {
    saving.value = false
  }
}

async function resetToDefaults() {
  const confirmed = await confirmAction({
    title: t('administration.branding.toasts.resetTitle'),
    message: t('administration.branding.toasts.resetMessage'),
    confirmLabel: t('administration.branding.toasts.resetConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  Object.assign(form, DEFAULT_BRANDING)
  removeLogo.value = Boolean(savedLogo.value)
  clearFileSelection()
  logoError.value = ''
  await persist('reset')
}

watch(
  () => [form.light_primary, form.light_secondary, form.dark_primary, form.dark_secondary],
  () => {
    if (loading.value || loadError.value) return
    previewBranding(form)
  },
)

onMounted(fetchBranding)
onBeforeUnmount(() => {
  revokePreview()
  restoreBranding()
})
</script>
