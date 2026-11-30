<template>
  <section class="space-y-4">
    <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div class="relative w-full sm:w-72">
          <label for="material-search" class="sr-only">{{ t('inventory.materials.search') }}</label>
          <Search class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle" aria-hidden="true" />
          <input
            id="material-search"
            v-model="search"
            type="search"
            :placeholder="t('inventory.materials.search')"
            :class="searchControlClasses"
          />
        </div>

        <select v-model="categoryFilter" :class="`${controlClasses} sm:w-44`" :aria-label="t('inventory.filters.category')">
          <option value="">{{ t('inventory.filters.allCategories') }}</option>
          <option v-for="category in CATEGORIES" :key="category" :value="category">
            {{ t(`inventory.materials.categories.${category}`) }}
          </option>
        </select>

        <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-fg-muted">
          <input v-model="lowOnly" type="checkbox" class="size-4 rounded border-line accent-accent" />
          {{ t('inventory.filters.lowStockOnly') }}
        </label>
      </div>

      <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openCreate">
        <template #icon><Plus class="size-4" aria-hidden="true" /></template>
        {{ t('inventory.materials.new') }}
      </Button>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-2">
      <p class="tabular text-xs text-fg-subtle" aria-live="polite">
        {{ t('inventory.materials.showing', { shown: filteredMaterials.length, total: materials.length }) }}
      </p>
      <Button v-if="hasFilters" variant="ghost" size="sm" @click="clearFilters">
        <template #icon><X class="size-4" aria-hidden="true" /></template>
        {{ t('inventory.filters.clear') }}
      </Button>
    </div>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
      <button type="button" class="ms-2 font-semibold underline" @click="load">
        {{ t('actions.retry') }}
      </button>
    </p>

    <div class="rounded-card border border-line bg-surface shadow-card">
      <p v-if="loading" class="px-4 py-6 text-sm text-fg-muted">{{ t('common.loading') }}</p>

      <EmptyState
        v-else-if="filteredMaterials.length === 0"
        :icon="Package"
        :title="hasFilters ? t('inventory.materials.emptyMatchTitle') : t('inventory.materials.emptyTitle')"
        :description="hasFilters ? t('inventory.materials.emptyMatchHint') : t('inventory.materials.emptyHint')"
      >
        <Button v-if="hasFilters" variant="secondary" size="sm" @click="clearFilters">
          {{ t('inventory.filters.clear') }}
        </Button>
        <Button v-else-if="canManage" size="sm" @click="openCreate">
          {{ t('inventory.materials.new') }}
        </Button>
      </EmptyState>

      <template v-else>
        <div class="hidden overflow-x-auto sm:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.materials.columns.material') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.materials.columns.category') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.materials.columns.onHand') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.materials.columns.reorder') }}</th>
                <th scope="col" class="px-3 py-2.5 text-end font-semibold">{{ t('inventory.materials.columns.unitCost') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.materials.columns.status') }}</th>
                <th v-if="canManage" scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('inventory.materials.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="material in filteredMaterials" :key="material.id" class="transition-colors hover:bg-surface-muted/60">
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="material.name" :ar="material.name_ar" />
                  </p>
                  <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ material.code }} · {{ material.unit }}</p>
                </td>
                <td class="px-3 py-3 text-fg-muted">
                  {{ t(`inventory.materials.categories.${material.category}`) }}
                </td>
                <td class="tabular px-3 py-3 text-end font-medium text-fg">
                  {{ formatNumber(material.on_hand, { maximumFractionDigits: 3 }) }}
                </td>
                <td class="tabular px-3 py-3 text-end text-fg-muted">
                  {{ formatNumber(material.reorder_point, { maximumFractionDigits: 3 }) }}
                </td>
                <td class="tabular px-3 py-3 text-end text-fg-muted">
                  {{ formatNumber(material.unit_cost, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(material)" dot>{{ statusLabel(material) }}</Badge>
                </td>
                <td v-if="canManage" class="px-3 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton
                      :label="t('actions.edit')"
                      size="sm"
                      @click="openEdit(material)"
                    >
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('actions.delete')"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="remove(material)"
                    >
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="divide-y divide-line sm:hidden">
          <li v-for="material in filteredMaterials" :key="material.id" class="space-y-2 px-4 py-3">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-medium text-fg">
                  <LocalizedText :en="material.name" :ar="material.name_ar" />
                </p>
                <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ material.code }} · {{ material.unit }}</p>
              </div>
              <Badge :tone="statusTone(material)" dot>{{ statusLabel(material) }}</Badge>
            </div>
            <dl class="grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.materials.columns.onHand') }}</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">
                  {{ formatNumber(material.on_hand, { maximumFractionDigits: 3 }) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('inventory.materials.columns.reorder') }}</dt>
                <dd class="tabular mt-0.5 text-fg-muted">
                  {{ formatNumber(material.reorder_point, { maximumFractionDigits: 3 }) }}
                </dd>
              </div>
            </dl>
            <div v-if="canManage" class="grid grid-cols-2 gap-2">
              <Button variant="secondary" size="sm" @click="openEdit(material)">{{ t('actions.edit') }}</Button>
              <Button variant="danger" size="sm" @click="remove(material)">{{ t('actions.delete') }}</Button>
            </div>
          </li>
        </ul>
      </template>
    </div>

    <Popup
      :title="editingId ? t('inventory.materials.editTitle') : t('inventory.materials.createTitle')"
      size="lg"
      :visible="showDialog"
      @update:visible="closeDialog"
    >
      <form id="material-form" class="space-y-4" novalidate @submit.prevent="submit">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field :label="t('inventory.materials.fields.name')" html-for="material-name" required :error="errors.name">
            <input
              id="material-name"
              v-model="form.name"
              type="text"
              maxlength="255"
              :class="controlClasses"
              :aria-invalid="errors.name ? true : undefined"
              @input="clearError('name')"
            />
          </Field>

          <div>
            <Field :label="t('common.arabic')" html-for="material-name-ar">
              <input id="material-name-ar" v-model="form.name_ar" type="text" maxlength="255" dir="rtl" lang="ar" :class="controlClasses" />
            </Field>
          </div>

          <Field
            :label="t('inventory.materials.fields.code')"
            html-for="material-code"
            required
            :hint="t('inventory.materials.hints.code')"
            :error="errors.code"
          >
            <input
              id="material-code"
              v-model="form.code"
              type="text"
              maxlength="64"
              dir="ltr"
              :class="controlClasses"
              :aria-invalid="errors.code ? true : undefined"
              @input="clearError('code')"
            />
          </Field>

          <Field :label="t('inventory.materials.fields.category')" html-for="material-category" required>
            <select id="material-category" v-model="form.category" :class="controlClasses">
              <option v-for="category in CATEGORIES" :key="category" :value="category">
                {{ t(`inventory.materials.categories.${category}`) }}
              </option>
            </select>
          </Field>

          <Field :label="t('inventory.materials.fields.unit')" html-for="material-unit" required :error="errors.unit">
            <input
              id="material-unit"
              v-model="form.unit"
              type="text"
              maxlength="20"
              :class="controlClasses"
              :aria-invalid="errors.unit ? true : undefined"
              @input="clearError('unit')"
            />
          </Field>

          <Field :label="t('inventory.materials.fields.unitCost')" html-for="material-cost" required :error="errors.unit_cost">
            <input
              id="material-cost"
              v-model="form.unit_cost"
              type="number"
              inputmode="decimal"
              min="0"
              step="0.01"
              :class="controlClasses"
              :aria-invalid="errors.unit_cost ? true : undefined"
              @input="clearError('unit_cost')"
            />
          </Field>

          <Field
            :label="t('inventory.materials.fields.reorderPoint')"
            html-for="material-reorder"
            :hint="t('inventory.materials.hints.reorderPoint')"
            :error="errors.reorder_point"
          >
            <input
              id="material-reorder"
              v-model="form.reorder_point"
              type="number"
              inputmode="decimal"
              min="0"
              step="0.001"
              :class="controlClasses"
              :aria-invalid="errors.reorder_point ? true : undefined"
              @input="clearError('reorder_point')"
            />
          </Field>

          <Field :label="t('inventory.materials.fields.safetyStock')" html-for="material-safety" :error="errors.safety_stock">
            <input
              id="material-safety"
              v-model="form.safety_stock"
              type="number"
              inputmode="decimal"
              min="0"
              step="0.001"
              :class="controlClasses"
              :aria-invalid="errors.safety_stock ? true : undefined"
              @input="clearError('safety_stock')"
            />
          </Field>
        </div>

        <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-fg-muted">
          <input v-model="form.is_active" type="checkbox" class="size-4 rounded border-line accent-accent" />
          {{ t('inventory.materials.fields.active') }}
        </label>

        <Field :label="t('inventory.materials.fields.notes')" html-for="material-notes">
          <textarea id="material-notes" v-model="form.notes" rows="2" :class="controlClasses" />
        </Field>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeDialog">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="material-form" :loading="saving">
            {{ editingId ? t('inventory.materials.saveChanges') : t('inventory.materials.create') }}
          </Button>
        </div>
      </template>
    </Popup>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { Package, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { useFormatters } from '@/composables/useFormatters'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

type Tone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface Material {
  id: number
  name: string
  name_ar?: string
  code: string
  category: string
  unit: string
  unit_cost: string
  reorder_point: string
  safety_stock: string
  is_active: boolean
  notes: string
  on_hand: string
  is_low_stock: boolean
}

interface MaterialForm {
  name: string
  name_ar: string
  code: string
  category: string
  unit: string
  unit_cost: string
  reorder_point: string
  safety_stock: string
  is_active: boolean
  notes: string
}

const CATEGORIES = ['raw', 'component', 'packaging', 'consumable'] as const

const { t } = useI18n()
const { number: formatNumber } = useFormatters()
const userStore = useUserStore()

const API = baseApiUrl
const MATERIALS_URL = `${API}/inventory/materials/`

const canManage = computed(() =>
  ['Admin', 'Production Manager', 'Production Planner', 'Supervisor'].includes(
    userStore.user?.role ?? '',
  ),
)

const materials = ref<Material[]>([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const categoryFilter = ref('')
const lowOnly = ref(false)

const showDialog = ref(false)
const editingId = ref<number | null>(null)
const saving = ref(false)
const errors = ref<Record<string, string>>({})

const emptyForm = (): MaterialForm => ({
  name: '',
  name_ar: '',
  code: '',
  category: 'raw',
  unit: 'pcs',
  unit_cost: '0',
  reorder_point: '0',
  safety_stock: '0',
  is_active: true,
  notes: '',
})

const form = reactive<MaterialForm>(emptyForm())

const hasFilters = computed(
  () => search.value.trim() !== '' || categoryFilter.value !== '' || lowOnly.value,
)

const statusTone = (material: Material): Tone => {
  if (!material.is_active) return 'neutral'
  return material.is_low_stock ? 'danger' : 'success'
}

const statusLabel = (material: Material) => {
  if (!material.is_active) return t('inventory.materials.status.inactive')
  return material.is_low_stock
    ? t('inventory.materials.status.low')
    : t('inventory.materials.status.ok')
}

const filteredMaterials = computed(() => {
  const query = search.value.trim().toLowerCase()
  return materials.value.filter((material) => {
    if (categoryFilter.value && material.category !== categoryFilter.value) return false
    if (lowOnly.value && !material.is_low_stock) return false
    if (!query) return true
    return [material.name, material.name_ar, material.code].some((value) =>
      (value ?? '').toLowerCase().includes(query),
    )
  })
})

const clearFilters = () => {
  search.value = ''
  categoryFilter.value = ''
  lowOnly.value = false
}

const load = async () => {
  loading.value = true
  error.value = ''
  try {
    const { data } = await axios.get(MATERIALS_URL)
    materials.value = Array.isArray(data) ? data : []
  } catch {
    error.value = t('inventory.materials.loadFailed')
  } finally {
    loading.value = false
  }
}

const clearError = (field: string) => {
  delete errors.value[field]
}

const openCreate = () => {
  editingId.value = null
  errors.value = {}
  Object.assign(form, emptyForm())
  showDialog.value = true
}

const openEdit = (material: Material) => {
  editingId.value = material.id
  errors.value = {}
  Object.assign(form, {
    name: material.name ?? '',
    name_ar: material.name_ar ?? '',
    code: material.code ?? '',
    category: material.category || 'raw',
    unit: material.unit || 'pcs',
    unit_cost: String(material.unit_cost ?? '0'),
    reorder_point: String(material.reorder_point ?? '0'),
    safety_stock: String(material.safety_stock ?? '0'),
    is_active: material.is_active,
    notes: material.notes ?? '',
  })
  showDialog.value = true
}

const closeDialog = () => {
  showDialog.value = false
  errors.value = {}
}

const validate = () => {
  const next: Record<string, string> = {}
  if (!form.name.trim()) next.name = t('validation.required')
  if (!form.code.trim()) next.code = t('validation.required')
  if (!form.unit.trim()) next.unit = t('validation.required')
  for (const field of ['unit_cost', 'reorder_point', 'safety_stock'] as const) {
    const value = Number(form[field])
    if (form[field] === '' || Number.isNaN(value) || value < 0) {
      next[field] = t('validation.number')
    }
  }
  return next
}

const applyApiErrors = (data: unknown) => {
  if (!data || typeof data !== 'object') return
  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    errors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const submit = async () => {
  if (saving.value) return
  errors.value = validate()
  if (Object.keys(errors.value).length) {
    toast.error(t('validation.fixErrors'))
    return
  }

  saving.value = true
  const payload = {
    name: form.name.trim(),
    name_ar: form.name_ar.trim(),
    code: form.code.trim(),
    category: form.category,
    unit: form.unit.trim(),
    unit_cost: form.unit_cost,
    reorder_point: form.reorder_point,
    safety_stock: form.safety_stock,
    is_active: form.is_active,
    notes: form.notes.trim(),
  }

  try {
    if (editingId.value) {
      await axios.patch(`${MATERIALS_URL}${editingId.value}/`, payload)
      toast.success(t('inventory.materials.updated'), payload.code)
    } else {
      await axios.post(MATERIALS_URL, payload)
      toast.success(t('inventory.materials.created'), payload.code)
    }
    showDialog.value = false
    await load()
  } catch (value) {
    applyApiErrors((value as { response?: { data?: unknown } })?.response?.data)
    toast.error(t('inventory.materials.saveFailed'))
  } finally {
    saving.value = false
  }
}

const remove = async (material: Material) => {
  const confirmed = await confirmAction({
    title: t('inventory.materials.deleteTitle'),
    message: t('inventory.materials.deleteMessage', {
      name: pickLocalized(material.name, material.name_ar),
    }),
    confirmLabel: t('actions.delete'),
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${MATERIALS_URL}${material.id}/`)
    toast.success(t('inventory.materials.deleted'), material.code)
    await load()
  } catch {
    toast.error(t('inventory.materials.deleteFailed'))
  }
}

onMounted(load)
</script>
