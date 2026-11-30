<template>
  <section class="space-y-4">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div class="relative w-full sm:w-80">
        <label for="warehouse-search" class="sr-only">{{ t('inventory.warehouses.search') }}</label>
        <Search class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle" aria-hidden="true" />
        <input
          id="warehouse-search"
          v-model="search"
          type="search"
          :placeholder="t('inventory.warehouses.search')"
          :class="searchControlClasses"
        />
      </div>

      <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="openCreate">
        <template #icon><Plus class="size-4" aria-hidden="true" /></template>
        {{ t('inventory.warehouses.new') }}
      </Button>
    </div>

    <p class="tabular text-xs text-fg-subtle" aria-live="polite">
      {{ t('inventory.warehouses.showing', { shown: filteredWarehouses.length, total: warehouses.length }) }}
    </p>

    <p v-if="error" class="rounded-card border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
      <button type="button" class="ms-2 font-semibold underline" @click="load">
        {{ t('actions.retry') }}
      </button>
    </p>

    <div class="rounded-card border border-line bg-surface shadow-card">
      <p v-if="loading" class="px-4 py-6 text-sm text-fg-muted">{{ t('common.loading') }}</p>

      <EmptyState
        v-else-if="filteredWarehouses.length === 0"
        :icon="Warehouse"
        :title="search.trim() ? t('inventory.warehouses.emptyMatchTitle') : t('inventory.warehouses.emptyTitle')"
        :description="search.trim() ? t('inventory.warehouses.emptyMatchHint') : t('inventory.warehouses.emptyHint')"
      >
        <Button v-if="canManage && !search.trim()" size="sm" @click="openCreate">
          {{ t('inventory.warehouses.new') }}
        </Button>
      </EmptyState>

      <template v-else>
        <div class="hidden overflow-x-auto sm:block">
          <table class="w-full text-start text-sm">
            <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
              <tr>
                <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('inventory.warehouses.columns.warehouse') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.warehouses.columns.location') }}</th>
                <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('inventory.warehouses.columns.status') }}</th>
                <th v-if="canManage" scope="col" class="px-3 py-2.5 text-end font-semibold">
                  {{ t('inventory.warehouses.columns.actions') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="warehouse in filteredWarehouses" :key="warehouse.id" class="transition-colors hover:bg-surface-muted/60">
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="warehouse.name" :ar="warehouse.name_ar" />
                  </p>
                  <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ warehouse.code }}</p>
                </td>
                <td class="px-3 py-3 text-fg-muted">
                  {{ pickLocalized(warehouse.location, warehouse.location_ar) || '—' }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="warehouse.is_active ? 'success' : 'neutral'" dot>
                    {{ warehouse.is_active ? t('inventory.warehouses.status.active') : t('inventory.warehouses.status.inactive') }}
                  </Badge>
                </td>
                <td v-if="canManage" class="px-3 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('actions.edit')" size="sm" @click="openEdit(warehouse)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('actions.delete')"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="remove(warehouse)"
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
          <li v-for="warehouse in filteredWarehouses" :key="warehouse.id" class="space-y-2 px-4 py-3">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-medium text-fg">
                  <LocalizedText :en="warehouse.name" :ar="warehouse.name_ar" />
                </p>
                <p class="tabular mt-0.5 text-xs text-fg-subtle">{{ warehouse.code }}</p>
              </div>
              <Badge :tone="warehouse.is_active ? 'success' : 'neutral'" dot>
                {{ warehouse.is_active ? t('inventory.warehouses.status.active') : t('inventory.warehouses.status.inactive') }}
              </Badge>
            </div>
            <div v-if="canManage" class="grid grid-cols-2 gap-2">
              <Button variant="secondary" size="sm" @click="openEdit(warehouse)">{{ t('actions.edit') }}</Button>
              <Button variant="danger" size="sm" @click="remove(warehouse)">{{ t('actions.delete') }}</Button>
            </div>
          </li>
        </ul>
      </template>
    </div>

    <Popup
      :title="editingId ? t('inventory.warehouses.editTitle') : t('inventory.warehouses.createTitle')"
      size="md"
      :visible="showDialog"
      @update:visible="closeDialog"
    >
      <form id="warehouse-form" class="space-y-4" novalidate @submit.prevent="submit">
        <div class="grid gap-4 sm:grid-cols-2">
          <Field :label="t('inventory.warehouses.fields.name')" html-for="warehouse-name" required :error="errors.name">
            <input
              id="warehouse-name"
              v-model="form.name"
              type="text"
              maxlength="255"
              :class="controlClasses"
              :aria-invalid="errors.name ? true : undefined"
              @input="clearError('name')"
            />
          </Field>

          <Field :label="t('common.arabic')" html-for="warehouse-name-ar">
            <input id="warehouse-name-ar" v-model="form.name_ar" type="text" maxlength="255" dir="rtl" lang="ar" :class="controlClasses" />
          </Field>

          <Field :label="t('inventory.warehouses.fields.code')" html-for="warehouse-code" required :error="errors.code">
            <input
              id="warehouse-code"
              v-model="form.code"
              type="text"
              maxlength="50"
              dir="ltr"
              :class="controlClasses"
              :aria-invalid="errors.code ? true : undefined"
              @input="clearError('code')"
            />
          </Field>

          <Field :label="t('inventory.warehouses.fields.location')" html-for="warehouse-location">
            <input id="warehouse-location" v-model="form.location" type="text" maxlength="255" :class="controlClasses" />
          </Field>

          <Field :label="t('common.arabic')" html-for="warehouse-location-ar">
            <input id="warehouse-location-ar" v-model="form.location_ar" type="text" maxlength="255" dir="rtl" lang="ar" :class="controlClasses" />
          </Field>
        </div>

        <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-fg-muted">
          <input v-model="form.is_active" type="checkbox" class="size-4 rounded border-line accent-accent" />
          {{ t('inventory.warehouses.fields.active') }}
        </label>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeDialog">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="warehouse-form" :loading="saving">
            {{ editingId ? t('inventory.warehouses.saveChanges') : t('inventory.warehouses.create') }}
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
import { Pencil, Plus, Search, Trash2, Warehouse } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import Field from '@/ui/Field.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { pickLocalized } from '@/i18n/helpers'

interface WarehouseRow {
  id: number
  name: string
  name_ar?: string
  code: string
  location: string
  location_ar?: string
  is_active: boolean
}

interface WarehouseForm {
  name: string
  name_ar: string
  code: string
  location: string
  location_ar: string
  is_active: boolean
}

const { t } = useI18n()
const userStore = useUserStore()

const API = baseApiUrl
const WAREHOUSES_URL = `${API}/inventory/warehouses/`

const canManage = computed(() =>
  ['Admin', 'Production Manager', 'Production Planner', 'Supervisor'].includes(
    userStore.user?.role ?? '',
  ),
)

const warehouses = ref<WarehouseRow[]>([])
const loading = ref(false)
const error = ref('')
const search = ref('')

const showDialog = ref(false)
const editingId = ref<number | null>(null)
const saving = ref(false)
const errors = ref<Record<string, string>>({})

const emptyForm = (): WarehouseForm => ({
  name: '',
  name_ar: '',
  code: '',
  location: '',
  location_ar: '',
  is_active: true,
})

const form = reactive<WarehouseForm>(emptyForm())

const filteredWarehouses = computed(() => {
  const query = search.value.trim().toLowerCase()
  if (!query) return warehouses.value
  return warehouses.value.filter((warehouse) =>
    [warehouse.name, warehouse.name_ar, warehouse.code, warehouse.location, warehouse.location_ar]
      .some((value) => (value ?? '').toLowerCase().includes(query)),
  )
})

const load = async () => {
  loading.value = true
  error.value = ''
  try {
    const { data } = await axios.get(WAREHOUSES_URL)
    warehouses.value = Array.isArray(data) ? data : []
  } catch {
    error.value = t('inventory.warehouses.loadFailed')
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

const openEdit = (warehouse: WarehouseRow) => {
  editingId.value = warehouse.id
  errors.value = {}
  Object.assign(form, {
    name: warehouse.name ?? '',
    name_ar: warehouse.name_ar ?? '',
    code: warehouse.code ?? '',
    location: warehouse.location ?? '',
    location_ar: warehouse.location_ar ?? '',
    is_active: warehouse.is_active,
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
    location: form.location.trim(),
    location_ar: form.location_ar.trim(),
    is_active: form.is_active,
  }

  try {
    if (editingId.value) {
      await axios.patch(`${WAREHOUSES_URL}${editingId.value}/`, payload)
      toast.success(t('inventory.warehouses.updated'), payload.code)
    } else {
      await axios.post(WAREHOUSES_URL, payload)
      toast.success(t('inventory.warehouses.created'), payload.code)
    }
    showDialog.value = false
    await load()
  } catch (value) {
    applyApiErrors((value as { response?: { data?: unknown } })?.response?.data)
    toast.error(t('inventory.warehouses.saveFailed'))
  } finally {
    saving.value = false
  }
}

const remove = async (warehouse: WarehouseRow) => {
  const confirmed = await confirmAction({
    title: t('inventory.warehouses.deleteTitle'),
    message: t('inventory.warehouses.deleteMessage', {
      name: pickLocalized(warehouse.name, warehouse.name_ar),
    }),
    confirmLabel: t('actions.delete'),
    tone: 'danger',
  })
  if (!confirmed) return

  try {
    await axios.delete(`${WAREHOUSES_URL}${warehouse.id}/`)
    toast.success(t('inventory.warehouses.deleted'), warehouse.code)
    await load()
  } catch {
    toast.error(t('inventory.warehouses.deleteFailed'))
  }
}

onMounted(load)
</script>
