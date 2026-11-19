<template>
  <div>
    <!-- Main Production Orders Popup -->
    <Popup modern
      :embedded="embedded"
      :visible="props.showProductionOrdersPopup"
      @update:visible="(value: boolean) => emit('update:showProductionOrdersPopup', value)"
      @update-dates="updateOrderDatesHandler"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="relative w-full sm:max-w-xs">
          <label for="order-search" class="sr-only">Search production orders</label>
          <Search
            class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="order-search"
            v-model="searchQuery"
            type="search"
            placeholder="Search orders or products"
            :class="searchControlClasses"
          />
        </div>

        <Button
          v-if="userRole === 'Production Manager'"
          @click="showCreateProductionOrdersPopup = true"
        >
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          Create order
        </Button>
      </div>

      <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="ordersLoading">Loading orders…</template>
        <template v-else>
          Showing {{ filteredOrders.length }} of {{ orders.length }}
          {{ orders.length === 1 ? 'order' : 'orders' }}
        </template>
      </p>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-left text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-4 py-2.5 font-semibold">Order</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">Product</th>
              <th scope="col" class="px-4 py-2.5 text-right font-semibold">Qty</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">Schedule</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">Status</th>
              <th scope="col" class="hidden px-4 py-2.5 text-right font-semibold 2xl:table-cell">
                Work orders
              </th>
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
              v-if="ordersLoading"
              :rows="4"
              :cols="userRole === 'Production Manager' ? 7 : 6"
            />
            <tr v-else-if="filteredOrders.length === 0">
              <td :colspan="userRole === 'Production Manager' ? 7 : 6">
                <EmptyState
                  :icon="ClipboardList"
                  :title="searchQuery ? 'No matching orders' : 'No production orders yet'"
                  :description="
                    searchQuery
                      ? 'Try a different order name or product.'
                      : 'Create an order to schedule work on the production line.'
                  "
                >
                  <Button
                    v-if="searchQuery"
                    variant="secondary"
                    size="sm"
                    @click="searchQuery = ''"
                  >
                    Clear search
                  </Button>
                  <Button
                    v-else-if="userRole === 'Production Manager'"
                    size="sm"
                    @click="showCreateProductionOrdersPopup = true"
                  >
                    Create order
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="order in filteredOrders"
                :key="order.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-4 py-3">
                  <p class="font-medium text-fg">{{ order.order_name }}</p>
                  <p class="mt-0.5 flex items-center gap-2 text-xs text-fg-subtle">
                    <span class="font-mono">#{{ order.id }}</span>
                    <Badge :tone="priorityTone(order.priority)">{{ order.priority }}</Badge>
                    <span class="tabular 2xl:hidden">
                      · {{ order.work_orders_count ?? 0 }}
                      {{ (order.work_orders_count ?? 0) === 1 ? 'work order' : 'work orders' }}
                    </span>
                  </p>
                </td>
                <td class="px-4 py-3 text-fg">{{ getProductName(order.product) }}</td>
                <td class="tabular px-4 py-3 text-right text-fg">{{ order.quantity }}</td>
                <td class="px-4 py-3 text-fg-muted">
                  <p>{{ formatDate(order.start_date) }}</p>
                  <p class="text-xs">→ {{ formatDate(order.end_date) }}</p>
                </td>
                <td class="px-4 py-3">
                  <Badge :tone="statusTone(order.status)" dot>{{ order.status }}</Badge>
                </td>
                <td class="hidden px-4 py-3 text-right text-fg tabular 2xl:table-cell">
                  {{ order.work_orders_count ?? 0 }}
                </td>
                <td v-if="userRole === 'Production Manager'" class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton label="Edit order" size="sm" @click="openEditPopup(order)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton label="Delete order" size="sm" @click="deleteOrder(order.id)">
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
        <div v-if="ordersLoading" class="grid gap-3" aria-hidden="true">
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
          v-else-if="filteredOrders.length === 0"
          :icon="ClipboardList"
          :title="searchQuery ? 'No matching orders' : 'No production orders yet'"
          :description="
            searchQuery
              ? 'Try a different order name or product.'
              : 'Create an order to schedule work on the production line.'
          "
        >
          <Button v-if="searchQuery" variant="secondary" size="sm" @click="searchQuery = ''">
            Clear search
          </Button>
          <Button
            v-else-if="userRole === 'Production Manager'"
            size="sm"
            @click="showCreateProductionOrdersPopup = true"
          >
            Create order
          </Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="order in filteredOrders"
            :key="order.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">{{ order.order_name }}</p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
              </div>
              <Badge :tone="statusTone(order.status)" dot>{{ order.status }}</Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">Product</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductName(order.product) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Quantity</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">{{ order.quantity }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">Start</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.start_date) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">End</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.end_date) }}</dd>
              </div>
            </dl>

            <div class="mt-3 flex items-center justify-between gap-3">
              <div class="flex items-center gap-2">
                <Badge :tone="priorityTone(order.priority)">{{ order.priority }}</Badge>
                <span class="text-xs text-fg-subtle">
                  {{ order.work_orders_count ?? 0 }} work
                  {{ (order.work_orders_count ?? 0) === 1 ? 'order' : 'orders' }}
                </span>
              </div>

              <div v-if="userRole === 'Production Manager'" class="flex items-center gap-1">
                <IconButton label="Edit order" size="sm" @click="openEditPopup(order)">
                  <Pencil class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton label="Delete order" size="sm" @click="deleteOrder(order.id)">
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create Order Popup -->
    <Popup modern
      title="Create production order"
      :visible="showCreateProductionOrdersPopup"
      @update:visible="(value: boolean) => (showCreateProductionOrdersPopup = value)"
    >
      <form class="space-y-5" @submit.prevent="submitOrder">
        <section>
          <h3 class="text-sm font-semibold text-fg">Order details</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Input v-model="orderName" label="Order name" required placeholder="Order name" />
            <Field label="Priority" html-for="create-order-priority">
              <select
                id="create-order-priority"
                v-model="priority"
                :class="controlClasses"
                required
              >
                <option>High</option>
                <option>Low</option>
              </select>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Product</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              label="Product"
              html-for="create-order-product"
              :hint="products.length ? undefined : 'No products available yet.'"
            >
              <select
                id="create-order-product"
                v-model="productId"
                :class="controlClasses"
                required
              >
                <option v-for="product in products" :key="product.id" :value="product.id">
                  {{ product.name }}
                </option>
              </select>
            </Field>

            <Field label="Quantity" html-for="create-order-quantity">
              <div class="flex items-center gap-2">
                <IconButton label="Decrease quantity" variant="outline" @click="decreaseQty">
                  <Minus class="size-4" aria-hidden="true" />
                </IconButton>
                <input
                  id="create-order-quantity"
                  :value="quantity"
                  type="number"
                  readonly
                  class="tabular h-11 w-16 rounded-control border border-line-strong bg-surface-muted text-center text-sm font-semibold text-fg"
                />
                <IconButton label="Increase quantity" variant="outline" @click="increaseQty">
                  <Plus class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Production parameters</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field label="Start date" html-for="create-order-start">
              <input
                id="create-order-start"
                v-model="startDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field label="End date" html-for="create-order-end">
              <input
                id="create-order-end"
                v-model="endDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field label="Production line" html-for="create-order-line">
              <select
                id="create-order-line"
                v-model="productionLine"
                :class="controlClasses"
                required
              >
                <option :value="null" disabled>Select production line</option>
                <option v-for="line in productionLines" :key="line.id" :value="line.id">
                  {{ line.line_name
                  }}{{ line.capacity_limit ? ` (Capacity: ${line.capacity_limit})` : '' }}
                </option>
              </select>
            </Field>
            <Field label="Status" html-for="create-order-status">
              <select id="create-order-status" v-model="status" :class="controlClasses" required>
                <option>Pending</option>
                <option>In Progress</option>
                <option>Cancelled</option>
              </select>
            </Field>
          </div>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showCreateProductionOrdersPopup = false">
            Cancel
          </Button>
          <Button @click="submitOrder">Create order</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit Order Popup -->
    <Popup modern
      title="Edit production order"
      :visible="showEditProductionOrdersPopup"
      @update:visible="(value: boolean) => (showEditProductionOrdersPopup = value)"
    >
      <form class="space-y-5" @submit.prevent="editOrder">
        <section>
          <h3 class="text-sm font-semibold text-fg">Order details</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Input v-model="orderName" label="Order name" required placeholder="Order name" />
            <Field label="Priority" html-for="edit-order-priority">
              <select id="edit-order-priority" v-model="priority" :class="controlClasses" required>
                <option>High</option>
                <option>Low</option>
              </select>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Product</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field label="Product" html-for="edit-order-product">
              <select id="edit-order-product" v-model="productId" :class="controlClasses" required>
                <option v-for="product in products" :key="product.id" :value="product.id">
                  {{ product.name }}
                </option>
              </select>
            </Field>

            <Field label="Quantity" html-for="edit-order-quantity">
              <div class="flex items-center gap-2">
                <IconButton label="Decrease quantity" variant="outline" @click="decreaseQty">
                  <Minus class="size-4" aria-hidden="true" />
                </IconButton>
                <input
                  id="edit-order-quantity"
                  :value="quantity"
                  type="number"
                  readonly
                  class="tabular h-11 w-16 rounded-control border border-line-strong bg-surface-muted text-center text-sm font-semibold text-fg"
                />
                <IconButton label="Increase quantity" variant="outline" @click="increaseQty">
                  <Plus class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">Production parameters</h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field label="Start date" html-for="edit-order-start">
              <input
                id="edit-order-start"
                v-model="startDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field label="End date" html-for="edit-order-end">
              <input
                id="edit-order-end"
                v-model="endDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field label="Production line" html-for="edit-order-line">
              <select id="edit-order-line" v-model="productionLine" :class="controlClasses" required>
                <option :value="null" disabled>Select production line</option>
                <option v-for="line in productionLines" :key="line.id" :value="line.id">
                  {{ line.line_name
                  }}{{ line.capacity_limit ? ` (Capacity: ${line.capacity_limit})` : '' }}
                </option>
              </select>
            </Field>
            <Field label="Status" html-for="edit-order-status">
              <select id="edit-order-status" v-model="status" :class="controlClasses" required>
                <option>Pending</option>
                <option>In Progress</option>
                <option>Completed</option>
                <option>Cancelled</option>
              </select>
            </Field>
          </div>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showEditProductionOrdersPopup = false">
            Cancel
          </Button>
          <Button @click="editOrder">Save changes</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { ClipboardList, Minus, Pencil, Plus, Search, Trash2 } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Input from '@/ui/Input.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'

const API_BASE_URL = `${baseApiUrl}/`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface Order {
  id: number
  order_name: string
  priority: string
  product: number
  quantity: number
  start_date: string
  end_date: string
  production_line: number
  status: string
  work_orders?: number[]
  work_orders_count?: number
}

interface Product {
  id: number
  name: string
  sku: string
  category: string
  specifications: string
}

const props = defineProps<{
  showProductionOrdersPopup: boolean
  embedded?: boolean
}>()

const emit = defineEmits(['update:showProductionOrdersPopup'])

const userStore = useUserStore()
const userRole = userStore.user?.role

const showCreateProductionOrdersPopup = ref(false)
const showEditProductionOrdersPopup = ref(false)
const orders = ref<Order[]>([])
const ordersLoading = ref(false)
const products = ref<Product[]>([])
const selectedOrderId = ref<number | null>(null)
const productionLines = ref<any[]>([])
const productionLine = ref<number | null>(null)
// Form fields
const orderName = ref('')
const priority = ref('High')
const productId = ref(1)
const quantity = ref(1)
const startDate = ref('')
const endDate = ref('')
// const productionLine = ref(1)
const status = ref('Pending')

const statusTone = (status: string): BadgeTone => {
  switch (status) {
    case 'Completed':
      return 'success'
    case 'In Progress':
      return 'info'
    case 'Cancelled':
      return 'danger'
    default:
      return 'warning'
  }
}

const priorityTone = (value: string): BadgeTone => (value === 'High' ? 'accent' : 'neutral')

/* Client-side filter over the already-fetched orders. */
const searchQuery = ref('')
const filteredOrders = computed(() => {
  const term = searchQuery.value.trim().toLowerCase()
  if (!term) return orders.value
  return orders.value.filter(
    (order) =>
      order.order_name.toLowerCase().includes(term) ||
      getProductName(order.product).toLowerCase().includes(term) ||
      String(order.id).includes(term),
  )
})

const increaseQty = () => {
  quantity.value++
}

const decreaseQty = () => {
  if (quantity.value > 1) quantity.value--
}

const resetCreateForm = () => {
  orderName.value = ''
  priority.value = 'High'
  productId.value = products.value[0]?.id || 1
  quantity.value = 1
  startDate.value = ''
  endDate.value = ''
  productionLine.value = 1
  status.value = 'Pending'
}

const formatDate = (dateString: string) => {
  const date = new Date(dateString)
  return date.toLocaleDateString() + ' ' + date.toLocaleTimeString()
}

const getProductName = (productId: number) => {
  const product = products.value.find((p) => p.id === productId)
  return product ? product.name : 'Unknown Product'
}

// Fetch all production orders
const fetchOrders = async () => {
  ordersLoading.value = true
  try {
    const response = await axios.get(`${API_BASE_URL}production-orders/`)
    orders.value = response.data
  } catch (error) {
    toast.error('Could not load production orders')
    console.error('Error fetching production orders:', error)
  } finally {
    ordersLoading.value = false
  }
}

// Fetch all products
const fetchProducts = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}products/`)
    products.value = response.data
    if (products.value.length > 0) {
      productId.value = products.value[0].id
    }
  } catch (error) {
    console.error('Error fetching products:', error)
  }
}

// Create a new production order
const submitOrder = async () => {
  try {
    const newOrder = {
      order_name: orderName.value,
      priority: priority.value,
      product: productId.value,
      quantity: quantity.value,
      start_date: new Date(startDate.value).toISOString(),
      end_date: new Date(endDate.value).toISOString(),
      production_line: productionLine.value,
      status: status.value,
    }

    const response = await axios.post(`${API_BASE_URL}production-orders/`, newOrder)
    orders.value.push(response.data)
    toast.success('Production order created', newOrder.order_name)
    showCreateProductionOrdersPopup.value = false
    resetCreateForm()
  } catch (error) {
    toast.error('Could not create the production order')
    console.error('Error creating production order:', error)
  }
}

// Edit an existing production order
const fetchProductionLines = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}production-lines/`)
    productionLines.value = response.data
    if (productionLines.value.length > 0) {
      productionLine.value = productionLines.value[0].id // Set default value
    }
  } catch (error) {
    console.error('Error fetching production lines:', error)
    toast.error('Could not load production lines')
  }
}

const editOrder = async () => {
  if (selectedOrderId.value) {
    try {
      const updatedOrder = {
        order_name: orderName.value,
        priority: priority.value,
        product: productId.value,
        quantity: quantity.value,
        start_date: new Date(startDate.value).toISOString(),
        end_date: new Date(endDate.value).toISOString(),
        production_line: productionLine.value,
        status: status.value,
      }

      const response = await axios.put(
        `${API_BASE_URL}production-orders/${selectedOrderId.value}/`,
        updatedOrder,
      )

      const index = orders.value.findIndex((order) => order.id === selectedOrderId.value)
      if (index !== -1) {
        orders.value[index] = response.data
      }

      toast.success('Production order updated', updatedOrder.order_name)
      showEditProductionOrdersPopup.value = false
      resetCreateForm()
    } catch (error) {
      toast.error('Could not update the production order')
      console.error('Error updating production order:', error)
    }
  }
}

// Delete a production order
const deleteOrder = async (id: number) => {
  const confirmed = await confirmAction({
    title: 'Delete this production order?',
    message: 'Its work orders and schedule will be removed. This cannot be undone.',
    confirmLabel: 'Delete order',
    tone: 'danger',
  })
  if (!confirmed) return

  const index = orders.value.findIndex((order) => order.id === id)
  if (index === -1) return
  const removed = orders.value[index]
  orders.value.splice(index, 1) // optimistic removal
  try {
    await axios.delete(`${API_BASE_URL}production-orders/${id}/`)
    toast.success('Production order deleted')
  } catch (error) {
    orders.value.splice(index, 0, removed) // rollback on failure
    toast.error('Could not delete the production order', 'Please try again.')
    console.error('Error deleting production order:', error)
  }
}

// Open the edit popup and populate the form with the selected order's data
const openEditPopup = (order: Order) => {
  selectedOrderId.value = order.id
  orderName.value = order.order_name
  priority.value = order.priority
  productId.value = order.product
  quantity.value = order.quantity
  startDate.value = order.start_date.slice(0, 16)
  endDate.value = order.end_date.slice(0, 16)
  productionLine.value = order.production_line
  status.value = order.status
  showEditProductionOrdersPopup.value = true
}

// Update order dates
const updateOrderDatesHandler = async (payload: {
  orderId: number
  newStartTime: string
  newEndTime: string
}) => {
  try {
    const orderToUpdate = orders.value.find((order) => order.id === payload.orderId)
    if (orderToUpdate) {
      const updatedOrder = {
        ...orderToUpdate,
        start_date: new Date(payload.newStartTime).toISOString(),
        end_date: new Date(payload.newEndTime).toISOString(),
      }

      const response = await axios.put(
        `${API_BASE_URL}production-orders/${payload.orderId}/`,
        updatedOrder,
      )

      const index = orders.value.findIndex((order) => order.id === payload.orderId)
      if (index !== -1) {
        orders.value[index] = response.data
      }
    }
  } catch (error) {
    console.error('Error updating order dates:', error)
    return false
  }
  return true
}

// Fetch data when component is mounted
onMounted(() => {
  fetchOrders()
  fetchProducts()
  fetchProductionLines()
})
</script>

