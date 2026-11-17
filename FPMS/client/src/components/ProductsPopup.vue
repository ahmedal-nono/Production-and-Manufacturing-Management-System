<template>
  <div>
    <Popup modern
      :embedded="embedded"
      :visible="showProductsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showProductsPopup', value)"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-xs">
            <label for="product-search" class="sr-only">Search products</label>
            <Search
              class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="product-search"
              v-model="searchQuery"
              type="search"
              placeholder="Search products or SKU"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="product-category" class="sr-only">Filter by category</label>
            <select id="product-category" v-model="selectedCategory" :class="controlClasses">
              <option value="">All categories</option>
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
          Add product
        </Button>
      </div>

      <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="loading">Loading products…</template>
        <template v-else>
          Showing {{ filteredProducts.length }} of {{ products.length }}
          {{ products.length === 1 ? 'product' : 'products' }}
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
          class="-m-1 grid size-8 shrink-0 place-items-center rounded-control hover:bg-danger/10"
          aria-label="Dismiss error"
          @click="error = null"
        >
          <X class="size-4" aria-hidden="true" />
        </button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-4 py-2.5 font-semibold">Product</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">Category</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">BOM</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">Workflow</th>
              <th
                v-if="userRole === 'Production Manager'"
                scope="col"
                class="px-4 py-2.5 text-right font-semibold"
              >
                Actions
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
                  :title="
                    searchQuery || selectedCategory ? 'No matching products' : 'No products yet'
                  "
                  :description="
                    searchQuery || selectedCategory
                      ? 'Try a different search term or category.'
                      : 'Products define what the plant builds; add the first one to get started.'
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
                    Clear filters
                  </Button>
                  <Button
                    v-else-if="userRole === 'Production Manager'"
                    size="sm"
                    @click="showCreateProductsPopup = true"
                  >
                    Add product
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
                  <p class="font-medium text-fg">{{ product.name }}</p>
                  <p class="mt-0.5 font-mono text-xs text-fg-subtle">
                    {{ product.sku || 'No SKU' }}
                  </p>
                </td>
                <td class="px-4 py-3">
                  <Badge tone="neutral">{{ product.category }}</Badge>
                </td>
                <td class="px-4 py-3">
                  <template v-if="product.bom">
                    <p class="text-fg">{{ product.bom.name }}</p>
                    <Badge class="mt-1" :tone="statusTone(product.bom.status)">
                      {{ product.bom.status }}
                    </Badge>
                  </template>
                  <span v-else class="text-fg-subtle">Not assigned</span>
                </td>
                <td class="px-4 py-3">
                  <span :class="product.workflow ? 'text-fg' : 'text-fg-subtle'">
                    {{ product.workflow ? product.workflow.name : 'Not assigned' }}
                  </span>
                </td>
                <td v-if="userRole === 'Production Manager'" class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton label="Edit product" size="sm" @click="openEditPopup(product)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      label="Delete product"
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
          :title="searchQuery || selectedCategory ? 'No matching products' : 'No products yet'"
          :description="
            searchQuery || selectedCategory
              ? 'Try a different search term or category.'
              : 'Products define what the plant builds; add the first one to get started.'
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
            Clear filters
          </Button>
          <Button
            v-else-if="userRole === 'Production Manager'"
            size="sm"
            @click="showCreateProductsPopup = true"
          >
            Add product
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
                <p class="truncate text-sm font-semibold text-fg">{{ product.name }}</p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">
                  {{ product.sku || 'No SKU' }}
                </p>
              </div>
              <Badge tone="neutral">{{ product.category }}</Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">BOM</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ product.bom ? product.bom.name : 'Not assigned' }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Workflow</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ product.workflow ? product.workflow.name : 'Not assigned' }}
                </dd>
              </div>
            </dl>

            <div v-if="userRole === 'Production Manager'" class="mt-3 flex gap-2">
              <Button variant="secondary" size="sm" block @click="openEditPopup(product)">
                <template #icon><Pencil class="size-4" aria-hidden="true" /></template>
                Edit
              </Button>
              <Button variant="ghost" size="sm" block @click="deleteProduct(product.id!)">
                <template #icon><Trash2 class="size-4" aria-hidden="true" /></template>
                Delete
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create Product Popup -->
    <Popup modern
      title="Create product"
      :visible="showCreateProductsPopup"
      @update:visible="showCreateProductsPopup = $event"
    >
      <form class="space-y-5" @submit.prevent="createProduct">
        <div class="grid gap-4 sm:grid-cols-2">
          <Input
            v-model="newProduct.name"
            label="Product name"
            required
            placeholder="Enter product name"
            :error="errors.name"
          />
          <Input
            v-model="newProduct.sku"
            label="SKU"
            placeholder="Auto-generated if left blank"
            :error="errors.sku"
          />

          <Field
            label="Category"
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

          <Field
            label="Specifications"
            html-for="create-product-specifications"
            :error="errors.specifications"
          >
            <textarea
              id="create-product-specifications"
              v-model="newProduct.specifications"
              :class="textareaClasses"
              rows="3"
              placeholder="Weight, dimensions, etc."
            ></textarea>
          </Field>
        </div>

        <div class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Workflow &amp; BOM</h3>
          <p class="mt-0.5 text-xs text-fg-subtle">
            Optional links that connect this product to its routing and bill of materials.
          </p>

          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              label="Workflow"
              html-for="create-product-workflow"
              :error="errors.workflow_id"
              :hint="workflowsLoading ? 'Loading workflows…' : 'Leave empty to assign later.'"
            >
              <select
                id="create-product-workflow"
                v-model="newProduct.workflow_id"
                :class="controlClasses"
                :disabled="workflowsLoading"
              >
                <option :value="null">Select workflow</option>
                <option v-for="workflow in workflows" :key="workflow.id" :value="workflow.id">
                  {{ workflow.name }} (Product: {{ workflow.product }})
                </option>
              </select>
            </Field>

            <Field
              label="BOM"
              html-for="create-product-bom"
              :error="errors.bom_id"
              :hint="bomsLoading ? 'Loading BOMs…' : 'Leave empty to assign later.'"
            >
              <select
                id="create-product-bom"
                v-model="newProduct.bom_id"
                :class="controlClasses"
                :disabled="bomsLoading"
              >
                <option :value="null">Select BOM</option>
                <option v-for="bom in boms" :key="bom.id" :value="bom.id">
                  {{ bom.name }} ({{ bom.status }})
                </option>
              </select>
            </Field>
          </div>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showCreateProductsPopup = false">Cancel</Button>
          <Button :loading="creatingProduct" @click="createProduct">Save product</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit Product Popup -->
    <Popup modern
      title="Edit product"
      :visible="showEditProductsPopup"
      @update:visible="showEditProductsPopup = $event"
    >
      <form class="space-y-5" @submit.prevent="editProduct">
        <div class="grid gap-4 sm:grid-cols-2">
          <Input
            v-model="newProduct.name"
            label="Product name"
            required
            placeholder="Enter product name"
            :error="errors.name"
          />
          <Input
            v-model="newProduct.sku"
            label="SKU"
            placeholder="Leave blank for auto generation"
            :error="errors.sku"
          />

          <Field
            label="Category"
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

          <Field
            label="Specifications"
            html-for="edit-product-specifications"
            :error="errors.specifications"
          >
            <textarea
              id="edit-product-specifications"
              v-model="newProduct.specifications"
              :class="textareaClasses"
              rows="3"
              placeholder="Weight, dimensions, etc."
            ></textarea>
          </Field>
        </div>

        <div class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Workflow &amp; BOM</h3>
          <p class="mt-0.5 text-xs text-fg-subtle">
            Optional links that connect this product to its routing and bill of materials.
          </p>

          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              label="Workflow"
              html-for="edit-product-workflow"
              :error="errors.workflow_id"
              :hint="workflowsLoading ? 'Loading workflows…' : 'Leave empty to unassign.'"
            >
              <select
                id="edit-product-workflow"
                v-model="newProduct.workflow_id"
                :class="controlClasses"
                :disabled="workflowsLoading"
              >
                <option :value="null">Select workflow</option>
                <option v-for="workflow in workflows" :key="workflow.id" :value="workflow.id">
                  {{ workflow.name }} (Product: {{ workflow.product }})
                </option>
              </select>
            </Field>

            <Field
              label="BOM"
              html-for="edit-product-bom"
              :error="errors.bom_id"
              :hint="bomsLoading ? 'Loading BOMs…' : 'Leave empty to unassign.'"
            >
              <select
                id="edit-product-bom"
                v-model="newProduct.bom_id"
                :class="controlClasses"
                :disabled="bomsLoading"
              >
                <option :value="null">Select BOM</option>
                <option v-for="bom in boms" :key="bom.id" :value="bom.id">
                  {{ bom.name }} ({{ bom.status }})
                </option>
              </select>
            </Field>
          </div>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showEditProductsPopup = false">Cancel</Button>
          <Button :loading="updatingProduct" @click="editProduct">Save changes</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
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
import { controlClasses, searchControlClasses, textareaClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'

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
  sku: string
  category: string
  specifications: string
  bom: {
    id: number
    name: string
    status: string
    product_code: string
    version: string
  } | null
  workflow: {
    id: number
    name: string
    description: string
    product: number
  } | null
  bom_id?: number | null
  workflow_id?: number | null
}

interface Workflow {
  id: number
  name: string
  description: string
  product: number
  assigned_work_center: number
  stages: any[]
}

interface BOM {
  id: number
  name: string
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

const categoryOptions: CategoryOption[] = [
  { value: 'Electronics', label: 'Electronics' },
  { value: 'Furniture', label: 'Furniture' },
  { value: 'Automotive', label: 'Automotive' },
  { value: 'Clothing', label: 'Clothing' },
  { value: 'Food', label: 'Food' },
  { value: 'Other', label: 'Other' }
]

// Computed
const filteredProducts = computed(() => {
  return products.value.filter((product) => {
    const matchesSearch =
      product.name.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
      (product.sku && product.sku.toLowerCase().includes(searchQuery.value.toLowerCase()))

    const matchesCategory =
      selectedCategory.value === '' || product.category === selectedCategory.value

    return matchesSearch && matchesCategory
  })
})

// Form data
const newProduct = ref<Product>({
  name: '',
  sku: '',
  category: 'Other',
  specifications: '',
  bom: null,
  workflow: null,
  bom_id: null,
  workflow_id: null
})

// Methods
const resetNewProduct = () => {
  newProduct.value = {
    name: '',
    sku: '',
    category: 'Other',
    specifications: '',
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
    errors.value.name = 'Product name is required'
    isValid = false
  }

  if (!newProduct.value.category) {
    errors.value.category = 'Category is required'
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
    error.value = 'Failed to fetch products'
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
      sku: newProduct.value.sku || undefined, // Send undefined if empty to let backend handle
      category: newProduct.value.category,
      specifications: newProduct.value.specifications,
      bom_id: newProduct.value.bom_id,
      workflow_id: newProduct.value.workflow_id
    }

    const response = await axios.post(`${API_BASE_URL}products/`, payload)

    // Fetch the complete product with relationships
    const completeProduct = await fetchProductDetails(response.data.id)
    if (completeProduct) {
      products.value.push(completeProduct)
    }

    toast.success('Product created', payload.name)
    showCreateProductsPopup.value = false
    resetNewProduct()
  } catch (err: any) {
    if (err.response?.data) {
      if (typeof err.response.data === 'object') {
        errors.value = err.response.data
        toast.error('Could not create the product', 'Please check the highlighted fields.')
      } else {
        error.value = err.response.data
        toast.error('Could not create the product', String(err.response.data))
      }
    } else {
      error.value = 'Failed to create product'
      toast.error('Could not create the product')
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
      sku: newProduct.value.sku || undefined,
      category: newProduct.value.category,
      specifications: newProduct.value.specifications,
      bom_id: newProduct.value.bom_id,
      workflow_id: newProduct.value.workflow_id
    }

    await axios.put(`${API_BASE_URL}products/${selectedProductId.value}/`, payload)

    // Refresh the product list to get updated relationships
    await fetchProducts()

    toast.success('Product updated', payload.name)
    showEditProductsPopup.value = false
    resetNewProduct()
  } catch (err: any) {
    if (err.response?.data) {
      if (typeof err.response.data === 'object') {
        errors.value = err.response.data
        toast.error('Could not update the product', 'Please check the highlighted fields.')
      } else {
        error.value = err.response.data
        toast.error('Could not update the product', String(err.response.data))
      }
    } else {
      error.value = 'Failed to update product'
      toast.error('Could not update the product')
    }
    console.error('Error updating product:', err)
  } finally {
    updatingProduct.value = false
  }
}

const deleteProduct = async (id: number) => {
  const confirmed = await confirmAction({
    title: 'Delete this product?',
    message:
      'The product and its links to workflows and BOMs will be removed. This cannot be undone.',
    confirmLabel: 'Delete product',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = products.value.findIndex((product) => product.id === id)
  if (index === -1) return
  const removed = products.value[index]
  products.value.splice(index, 1) // optimistic removal

  try {
    await axios.delete(`${API_BASE_URL}products/${id}/`)
    toast.success('Product deleted')
  } catch (err) {
    products.value.splice(index, 0, removed) // rollback on failure
    error.value = 'Failed to delete product'
    toast.error('Could not delete the product', 'Please try again.')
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

<style>
button {
  cursor: pointer;
}
button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>