<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showProductsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showProductsPopup', value)"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-xs">
            <label for="product-search" class="sr-only">{{ t('products.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="product-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('products.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="product-category" class="sr-only">{{ t('products.filterCategory') }}</label>
            <select id="product-category" v-model="selectedCategory" :class="controlClasses">
              <option value="">{{ t('common.allCategories') }}</option>
              <option
                v-for="category in categoryOptions"
                :key="category.value"
                :value="category.value"
              >
                {{ category.label }}
              </option>
            </select>
          </div>
        </div>

        <Button
          v-if="userRole === 'Production Manager'"
          @click="showCreateProductsPopup = true"
        >
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('products.add') }}
        </Button>
      </div>

      <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="loading">{{ t('products.loading') }}</template>
        <template v-else>
          {{
            t(
              'products.showing',
              { shown: filteredProducts.length, total: products.length },
              products.length,
            )
          }}
        </template>
      </p>

      <div
        v-if="error"
        role="alert"
        class="mt-3 flex items-start gap-2 rounded-control border border-danger/30 bg-danger-soft px-3 py-2.5 text-sm text-danger"
      >
        <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p class="min-w-0 flex-1">{{ error }}</p>
        <button
          type="button"
          class="-m-1 grid size-8 shrink-0 cursor-pointer place-items-center rounded-control hover:bg-danger/10"
          :aria-label="t('actions.dismiss')"
          @click="error = null"
        >
          <X class="size-4" aria-hidden="true" />
        </button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('products.columns.product') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('products.columns.category') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('products.columns.bom') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('products.columns.workflow') }}</th>
              <th
                v-if="userRole === 'Production Manager'"
                scope="col"
                class="px-4 py-2.5 text-end font-semibold"
              >
                {{ t('products.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows
              v-if="loading"
              :rows="4"
              :cols="userRole === 'Production Manager' ? 5 : 4"
            />
            <tr v-else-if="filteredProducts.length === 0">
              <td :colspan="userRole === 'Production Manager' ? 5 : 4">
                <EmptyState
                  :icon="Package"
                  :title="hasFilters ? t('products.emptyMatchTitle') : t('products.emptyTitle')"
                  :description="
                    hasFilters ? t('products.emptyMatchHint') : t('products.emptyHint')
                  "
                >
                  <Button
                    v-if="searchQuery || selectedCategory"
                    variant="secondary"
                    size="sm"
                    @click="
                      searchQuery = '';
                      selectedCategory = ''
                    "
                  >
                    {{ t('products.clearFilters') }}
                  </Button>
                  <Button
                    v-else-if="userRole === 'Production Manager'"
                    size="sm"
                    @click="showCreateProductsPopup = true"
                  >
                    {{ t('products.add') }}
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="product in filteredProducts"
                :key="product.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="product.name" :ar="product.name_ar" />
                  </p>
                  <p class="mt-0.5 font-mono text-xs text-fg-subtle">
                    {{ product.sku || t('products.noSku') }}
                  </p>
                </td>
                <td class="px-4 py-3">
                  <Badge tone="neutral">{{ enumLabel('productCategory', product.category) }}</Badge>
                </td>
                <td class="px-4 py-3">
                  <template v-if="product.bom">
                    <p class="text-fg">
                      <LocalizedText :en="product.bom.name" :ar="product.bom.name_ar" />
                    </p>
                    <Badge class="mt-1" :tone="statusTone(product.bom.status)">
                      {{ enumLabel('bomStatus', product.bom.status) }}
                    </Badge>
                  </template>
                  <span v-else class="text-fg-subtle">{{ t('products.notAssigned') }}</span>
                </td>
                <td class="px-4 py-3">
                  <span :class="product.workflow ? 'text-fg' : 'text-fg-subtle'">
                    <LocalizedText
                      v-if="product.workflow"
                      :en="product.workflow.name"
                      :ar="product.workflow.name_ar"
                    />
                    <template v-else>{{ t('products.notAssigned') }}</template>
                  </span>
                </td>
                <td v-if="userRole === 'Production Manager'" class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('products.edit')" size="sm" @click="openEditPopup(product)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('products.delete')"
                      size="sm"
                      @click="deleteProduct(product.id!)"
                    >
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- Mobile cards -->
      <div class="mt-3 md:hidden">
        <div v-if="loading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
          >
            <div class="h-4 w-1/2 rounded bg-surface-muted" />
            <div class="mt-2 h-3 w-1/3 rounded bg-surface-muted" />
            <div class="mt-4 h-3 w-2/3 rounded bg-surface-muted" />
          </div>
        </div>

        <EmptyState
          v-else-if="filteredProducts.length === 0"
          :icon="Package"
          :title="hasFilters ? t('products.emptyMatchTitle') : t('products.emptyTitle')"
          :description="hasFilters ? t('products.emptyMatchHint') : t('products.emptyHint')"
        >
          <Button v-if="hasFilters" variant="secondary" size="sm" @click="clearFilters">
            {{ t('products.clearFilters') }}
          </Button>
          <Button
            v-else-if="userRole === 'Production Manager'"
            size="sm"
            @click="showCreateProductsPopup = true"
          >
            {{ t('products.add') }}
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="product in filteredProducts"
            :key="product.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="product.name" :ar="product.name_ar" />
                </p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">
                  {{ product.sku || t('products.noSku') }}
                </p>
              </div>
              <Badge tone="neutral">{{ enumLabel('productCategory', product.category) }}</Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('products.columns.bom') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  <LocalizedText
                    v-if="product.bom"
                    :en="product.bom.name"
                    :ar="product.bom.name_ar"
                  />
                  <template v-else>{{ t('products.notAssigned') }}</template>
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('products.columns.workflow') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  <LocalizedText
                    v-if="product.workflow"
                    :en="product.workflow.name"
                    :ar="product.workflow.name_ar"
                  />
                  <template v-else>{{ t('products.notAssigned') }}</template>
                </dd>
              </div>
            </dl>

            <div v-if="userRole === 'Production Manager'" class="mt-3 flex gap-2">
              <Button variant="secondary" size="sm" block @click="openEditPopup(product)">
                <template #icon><Pencil class="size-4" aria-hidden="true" /></template>
                {{ t('actions.edit') }}
              </Button>
              <Button variant="ghost" size="sm" block @click="deleteProduct(product.id!)">
                <template #icon><Trash2 class="size-4" aria-hidden="true" /></template>
                {{ t('actions.delete') }}
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create Product Popup -->
    <Popup
      :title="t('products.createTitle')"
      :visible="showCreateProductsPopup"
      @update:visible="showCreateProductsPopup = $event"
    >
      <form class="space-y-5" @submit.prevent="createProduct">
        <div class="grid gap-4 sm:grid-cols-2">
          <BilingualField
            v-model="newProduct.name"
            :ar="newProduct.name_ar"
            :label="t('products.fields.name')"
            required
            :placeholder="t('products.placeholders.name')"
            :error="errors.name"
          />
          <Input
            v-model="newProduct.sku"
            :label="t('products.fields.sku')"
            :placeholder="t('products.placeholders.sku')"
            dir="ltr"
            :error="errors.sku"
          />

          <Field
            :label="t('products.fields.category')"
            required
            html-for="create-product-category"
            :error="errors.category"
          >
            <select
              id="create-product-category"
              v-model="newProduct.category"
              :class="controlClasses"
              required
            >
              <option
                v-for="category in categoryOptions"
                :key="category.value"
                :value="category.value"
              >
                {{ category.label }}
              </option>
            </select>
          </Field>

          <TranslationTabs
            id="create-product-specifications"
            v-model="newProduct.specifications"
            :ar="newProduct.specifications_ar"
            :label="t('products.fields.specifications')"
            :placeholder="t('products.placeholders.specifications')"
            :error="errors.specifications"
            :rows="3"
          />
        </div>

        <div class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">{{ t('products.links.title') }}</h3>
          <p class="mt-0.5 text-xs text-fg-subtle">
            {{ t('products.links.hint') }}
          </p>

          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              :label="t('products.fields.workflow')"
              html-for="create-product-workflow"
              :error="errors.workflow_id"
              :hint="
                workflowsLoading ? t('products.links.loadingWorkflows') : t('products.links.leaveEmpty')
              "
            >
              <select
                id="create-product-workflow"
                v-model="newProduct.workflow_id"
                :class="controlClasses"
                :disabled="workflowsLoading"
              >
                <option :value="null">{{ t('products.placeholders.workflow') }}</option>
                <option v-for="workflow in workflows" :key="workflow.id" :value="workflow.id">
                  {{ pickLocalized(workflow.name, workflow.name_ar) }} ({{
                    t('products.links.product', { name: workflow.product })
                  }})
                </option>
              </select>
            </Field>

            <Field
              :label="t('products.fields.bom')"
              html-for="create-product-bom"
              :error="errors.bom_id"
              :hint="bomsLoading ? t('products.links.loadingBoms') : t('products.links.leaveEmpty')"
            >
              <select
                id="create-product-bom"
                v-model="newProduct.bom_id"
                :class="controlClasses"
                :disabled="bomsLoading"
              >
                <option :value="null">{{ t('products.placeholders.bom') }}</option>
                <option v-for="bom in boms" :key="bom.id" :value="bom.id">
                  {{ pickLocalized(bom.name, bom.name_ar) }} ({{ enumLabel('bomStatus', bom.status) }})
                </option>
              </select>
            </Field>
          </div>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showCreateProductsPopup = false">{{ t('actions.cancel') }}</Button>
          <Button :loading="creatingProduct" @click="createProduct">{{ t('products.save') }}</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit Product Popup -->
    <Popup
      :title="t('products.editTitle')"
      :visible="showEditProductsPopup"
      @update:visible="showEditProductsPopup = $event"
    >
      <form class="space-y-5" @submit.prevent="editProduct">
        <div class="grid gap-4 sm:grid-cols-2">
          <Input
            v-model="newProduct.name"
            :label="t('products.fields.name')"
            required
            :placeholder="t('products.placeholders.name')"
            :error="errors.name"
          />
          <Input
            v-model="newProduct.sku"
            :label="t('products.fields.sku')"
            :placeholder="t('products.placeholders.skuEdit')"
            dir="ltr"
            :error="errors.sku"
          />

          <Field
            :label="t('products.fields.category')"
            required
            html-for="edit-product-category"
            :error="errors.category"
          >
            <select
              id="edit-product-category"
              v-model="newProduct.category"
              :class="controlClasses"
              required
            >
              <option
                v-for="category in categoryOptions"
                :key="category.value"
                :value="category.value"
              >
                {{ category.label }}
              </option>
            </select>
          </Field>

          <TranslationTabs
            id="edit-product-specifications"
            v-model="newProduct.specifications"
            :ar="newProduct.specifications_ar"
            :label="t('products.fields.specifications')"
            :placeholder="t('products.placeholders.specifications')"
            :error="errors.specifications"
            :rows="3"
          />
        </div>

        <div class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">{{ t('products.links.title') }}</h3>
          <p class="mt-0.5 text-xs text-fg-subtle">{{ t('products.links.hint') }}</p>

          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              :label="t('products.fields.workflow')"
              html-for="edit-product-workflow"
              :error="errors.workflow_id"
              :hint="
                workflowsLoading
                  ? t('products.links.loadingWorkflows')
                  : t('products.links.leaveEmptyEdit')
              "
            >
              <select
                id="edit-product-workflow"
                v-model="newProduct.workflow_id"
                :class="controlClasses"
                :disabled="workflowsLoading"
              >
                <option :value="null">{{ t('products.placeholders.workflow') }}</option>
                <option v-for="workflow in workflows" :key="workflow.id" :value="workflow.id">
                  {{ workflow.name }}
                  ({{ t('products.links.product', { name: workflow.product }) }})
                </option>
              </select>
            </Field>

            <Field
              :label="t('products.fields.bom')"
              html-for="edit-product-bom"
              :error="errors.bom_id"
              :hint="
                bomsLoading ? t('products.links.loadingBoms') : t('products.links.leaveEmptyEdit')
              "
            >
              <select
                id="edit-product-bom"
                v-model="newProduct.bom_id"
                :class="controlClasses"
                :disabled="bomsLoading"
              >
                <option :value="null">{{ t('products.placeholders.bom') }}</option>
                <option v-for="bom in boms" :key="bom.id" :value="bom.id">
                  {{ bom.name }} ({{ enumLabel('bomStatus', bom.status) }})
                </option>
              </select>
            </Field>
          </div>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showEditProductsPopup = false">{{ t('actions.cancel') }}</Button>
          <Button :loading="updatingProduct" @click="editProduct">{{ t('products.saveChanges') }}</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { CircleAlert, Package, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Input from '@/ui/Input.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import BilingualField from '@/ui/BilingualField.vue'
import TranslationTabs from '@/ui/TranslationTabs.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'

const { t } = useI18n()
const API_BASE_URL = `${baseApiUrl}/`

type StatusTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

/** Map a BOM status string onto a badge tone without assuming a fixed vocabulary. */
const statusTone = (status: string): StatusTone => {
  const value = (status || '').toLowerCase()
  if (value.includes('approv') || value.includes('active') || value.includes('releas')) {
    return 'success'
  }
  if (value.includes('draft') || value.includes('pending') || value.includes('review')) {
    return 'warning'
  }
  if (value.includes('archiv') || value.includes('obsolete') || value.includes('reject')) {
    return 'neutral'
  }
  return 'info'
}

interface Product {
  id?: number
  name: string
  name_ar?: string
  sku: string
  category: string
  specifications: string
  specifications_ar?: string
  bom: {
    id: number
    name: string
    name_ar?: string
    status: string
    product_code: string
    version: string
  } | null
  workflow: {
    id: number
    name: string
    name_ar?: string
    description: string
    product: number
  } | null
  bom_id?: number | null
  workflow_id?: number | null
}

interface Workflow {
  id: number
  name: string
  name_ar?: string
  description: string
  product: number
  assigned_work_center: number
  stages: any[]
}

interface BOM {
  id: number
  name: string
  name_ar?: string
  product_code: string
  version: string
  status: string
  last_updated: string
  components: Component[]
}

interface Component {
  id: number
  name: string
  part_number: string
  quantity: number
  unit: string
  unit_cost: string
}

interface CategoryOption {
  value: string
  label: string
}

// State
const showCreateProductsPopup = ref(false)
const showEditProductsPopup = ref(false)
const selectedProductId = ref<number | null>(null)
const products = ref<Product[]>([])
const workflows = ref<Workflow[]>([])
const boms = ref<BOM[]>([])
const loading = ref(false)
const workflowsLoading = ref(false)
const bomsLoading = ref(false)
const creatingProduct = ref(false)
const updatingProduct = ref(false)
const error = ref<string | null>(null)
const errors = ref<Record<string, string>>({})

const userStore = useUserStore()
const userRole = userStore.user?.role

// Props & Emits
defineProps<{
  showProductsPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits(['close', 'submit', 'update:showProductsPopup'])

// Filters
const searchQuery = ref('')
const selectedCategory = ref('')

const categoryOptions = computed<CategoryOption[]>(() =>
  ['Electronics', 'Furniture', 'Automotive', 'Clothing', 'Food', 'Other'].map((value) => ({
    value,
    label: enumLabel('productCategory', value),
  })),
)

const hasFilters = computed(() => Boolean(searchQuery.value || selectedCategory.value))

function clearFilters() {
  searchQuery.value = ''
  selectedCategory.value = ''
}

// Computed
const filteredProducts = computed(() => {
  return products.value.filter((product) => {
    const matchesSearch =
      product.name.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
      (product.name_ar || '').toLowerCase().includes(searchQuery.value.toLowerCase()) ||
      (product.sku && product.sku.toLowerCase().includes(searchQuery.value.toLowerCase()))

    const matchesCategory =
      selectedCategory.value === '' || product.category === selectedCategory.value

    return matchesSearch && matchesCategory
  })
})

// Form data
const newProduct = ref<Product>({
  name: '',
  name_ar: '',
  sku: '',
  category: 'Other',
  specifications: '',
  specifications_ar: '',
  bom: null,
  workflow: null,
  bom_id: null,
  workflow_id: null
})

// Methods
const resetNewProduct = () => {
  newProduct.value = {
    name: '',
    name_ar: '',
    sku: '',
    category: 'Other',
    specifications: '',
    specifications_ar: '',
    bom: null,
    workflow: null,
    bom_id: null,
    workflow_id: null
  }
  errors.value = {}
}

const validateProduct = (): boolean => {
  errors.value = {}
  let isValid = true

  if (!newProduct.value.name.trim()) {
    errors.value.name = t('products.validation.nameRequired')
    isValid = false
  }

  if (!newProduct.value.category) {
    errors.value.category = t('products.validation.categoryRequired')
    isValid = false
  }

  return isValid
}

const fetchProducts = async () => {
  try {
    loading.value = true
    const response = await axios.get(`${API_BASE_URL}products/`)
    products.value = response.data.map((product: any) => ({
      ...product,
      bom_id: product.bom?.id || null,
      workflow_id: product.workflow?.id || null
    }))
  } catch (err) {
    error.value = t('products.loadFailed')
    console.error('Error fetching products:', err)
  } finally {
    loading.value = false
  }
}

const fetchWorkflows = async () => {
  try {
    workflowsLoading.value = true
    const response = await axios.get(`${API_BASE_URL}workflows/`)
    workflows.value = response.data
  } catch (err) {
    console.error('Error fetching workflows:', err)
  } finally {
    workflowsLoading.value = false
  }
}

const fetchBOMs = async () => {
  try {
    bomsLoading.value = true
    const response = await axios.get(`${API_BASE_URL}boms/`)
    boms.value = response.data
  } catch (err) {
    console.error('Error fetching BOMs:', err)
  } finally {
    bomsLoading.value = false
  }
}

const createProduct = async () => {
  if (!validateProduct()) return

  try {
    creatingProduct.value = true
    const payload = {
      name: newProduct.value.name,
      name_ar: newProduct.value.name_ar || '',
      sku: newProduct.value.sku || undefined, // Send undefined if empty to let backend handle
      category: newProduct.value.category,
      specifications: newProduct.value.specifications,
      specifications_ar: newProduct.value.specifications_ar || '',
      bom_id: newProduct.value.bom_id,
      workflow_id: newProduct.value.workflow_id
    }

    const response = await axios.post(`${API_BASE_URL}products/`, payload)

    // Fetch the complete product with relationships
    const completeProduct = await fetchProductDetails(response.data.id)
    if (completeProduct) {
      products.value.push(completeProduct)
    }

    toast.success(t('products.created'), payload.name)
    showCreateProductsPopup.value = false
    resetNewProduct()
  } catch (err: any) {
    if (err.response?.data) {
      if (typeof err.response.data === 'object') {
        errors.value = err.response.data
        toast.error(t('products.createFailed'), t('validation.fixErrors'))
      } else {
        error.value = err.response.data
        toast.error(t('products.createFailed'), String(err.response.data))
      }
    } else {
      error.value = t('products.createFailed')
      toast.error(t('products.createFailed'))
    }
    console.error('Error creating product:', err)
  } finally {
    creatingProduct.value = false
  }
}

const editProduct = async () => {
  if (!selectedProductId.value || !validateProduct()) return

  try {
    updatingProduct.value = true
    const payload = {
      name: newProduct.value.name,
      name_ar: newProduct.value.name_ar || '',
      sku: newProduct.value.sku || undefined,
      category: newProduct.value.category,
      specifications: newProduct.value.specifications,
      specifications_ar: newProduct.value.specifications_ar || '',
      bom_id: newProduct.value.bom_id,
      workflow_id: newProduct.value.workflow_id
    }

    await axios.put(`${API_BASE_URL}products/${selectedProductId.value}/`, payload)

    // Refresh the product list to get updated relationships
    await fetchProducts()

    toast.success(t('products.updated'), payload.name)
    showEditProductsPopup.value = false
    resetNewProduct()
  } catch (err: any) {
    if (err.response?.data) {
      if (typeof err.response.data === 'object') {
        errors.value = err.response.data
        toast.error(t('products.updateFailed'), t('validation.fixErrors'))
      } else {
        error.value = err.response.data
        toast.error(t('products.updateFailed'), String(err.response.data))
      }
    } else {
      error.value = t('products.updateFailed')
      toast.error(t('products.updateFailed'))
    }
    console.error('Error updating product:', err)
  } finally {
    updatingProduct.value = false
  }
}

const deleteProduct = async (id: number) => {
  const confirmed = await confirmAction({
    title: t('products.deleteTitle'),
    message: t('products.deleteMessage'),
    confirmLabel: t('products.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = products.value.findIndex((product) => product.id === id)
  if (index === -1) return
  const removed = products.value[index]
  products.value.splice(index, 1) // optimistic removal

  try {
    await axios.delete(`${API_BASE_URL}products/${id}/`)
    toast.success(t('products.deleted'))
  } catch (err) {
    products.value.splice(index, 0, removed) // rollback on failure
    error.value = t('products.deleteFailed')
    toast.error(t('products.deleteFailed'), t('products.retryHint'))
    console.error('Error deleting product:', err)
  }
}

const fetchProductDetails = async (productId: number) => {
  try {
    const response = await axios.get(`${API_BASE_URL}products/${productId}/`)
    return {
      ...response.data,
      bom_id: response.data.bom?.id || null,
      workflow_id: response.data.workflow?.id || null
    }
  } catch (err) {
    console.error('Error fetching product details:', err)
    return null
  }
}

const openEditPopup = async (product: Product) => {
  selectedProductId.value = product.id || null
  const fullProduct = await fetchProductDetails(product.id!)
  if (fullProduct) {
    newProduct.value = { 
      ...fullProduct,
      bom_id: fullProduct.bom?.id || null,
      workflow_id: fullProduct.workflow?.id || null
    }
  } else {
    newProduct.value = { ...product }
  }
  showEditProductsPopup.value = true
}

// Lifecycle
onMounted(() => {
  fetchProducts()
  fetchWorkflows()
  fetchBOMs()
})
</script>

