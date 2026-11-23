<template>
  <div>
    <!-- Main Production Orders Popup -->
    <Popup
      :embedded="embedded"
      :visible="props.showProductionOrdersPopup"
      @update:visible="(value: boolean) => emit('update:showProductionOrdersPopup', value)"
      @update-dates="updateOrderDatesHandler"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="relative w-full sm:max-w-xs">
          <label for="order-search" class="sr-only">{{ t('productionOrders.searchLabel') }}</label>
          <Search
            class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
            aria-hidden="true"
          />
          <input
            id="order-search"
            v-model="searchQuery"
            type="search"
            :placeholder="t('productionOrders.searchPlaceholder')"
            :class="searchControlClasses"
          />
        </div>

        <Button
          v-if="userRole === 'Production Manager'"
          @click="showCreateProductionOrdersPopup = true"
        >
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('productionOrders.create') }}
        </Button>
      </div>

      <p class="mt-3 text-xs text-fg-subtle" aria-live="polite">
        <template v-if="ordersLoading">{{ t('productionOrders.loading') }}</template>
        <template v-else>
          {{
            t(
              'productionOrders.showing',
              { shown: filteredOrders.length, total: orders.length },
              orders.length,
            )
          }}
        </template>
      </p>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('productionOrders.columns.order') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('productionOrders.columns.product') }}</th>
              <th scope="col" class="px-4 py-2.5 text-end font-semibold">{{ t('productionOrders.columns.qty') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('productionOrders.columns.schedule') }}</th>
              <th scope="col" class="px-4 py-2.5 font-semibold">{{ t('productionOrders.columns.status') }}</th>
              <th scope="col" class="hidden px-4 py-2.5 text-end font-semibold 2xl:table-cell">
                {{ t('productionOrders.columns.workOrders') }}
              </th>
              <th
                v-if="userRole === 'Production Manager'"
                scope="col"
                class="px-4 py-2.5 text-end font-semibold"
              >
                {{ t('productionOrders.columns.actions') }}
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
                  :title="
                    searchQuery ? t('productionOrders.emptyMatchTitle') : t('productionOrders.emptyTitle')
                  "
                  :description="
                    searchQuery ? t('productionOrders.emptyMatchHint') : t('productionOrders.emptyHint')
                  "
                >
                  <Button
                    v-if="searchQuery"
                    variant="secondary"
                    size="sm"
                    @click="searchQuery = ''"
                  >
                    {{ t('productionOrders.clearSearch') }}
                  </Button>
                  <Button
                    v-else-if="userRole === 'Production Manager'"
                    size="sm"
                    @click="showCreateProductionOrdersPopup = true"
                  >
                    {{ t('productionOrders.create') }}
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
                  <p class="font-medium text-fg">
                    <LocalizedText :en="order.order_name" :ar="order.order_name_ar" />
                  </p>
                  <p class="mt-0.5 flex items-center gap-2 text-xs text-fg-subtle">
                    <span class="font-mono">#{{ order.id }}</span>
                    <Badge :tone="priorityTone(order.priority)">
                      {{ enumLabel('priority', order.priority) }}
                    </Badge>
                    <span class="tabular 2xl:hidden">
                      ·
                      {{
                        t(
                          'productionOrders.workOrderCount',
                          { count: order.work_orders_count ?? 0 },
                          order.work_orders_count ?? 0,
                        )
                      }}
                    </span>
                  </p>
                </td>
                <td class="px-4 py-3 text-fg">{{ getProductName(order.product) }}</td>
                <td class="tabular px-4 py-3 text-end text-fg">{{ order.quantity }}</td>
                <td class="px-4 py-3 text-fg-muted">
                  <p>{{ formatDate(order.start_date) }}</p>
                  <p class="text-xs">→ {{ formatDate(order.end_date) }}</p>
                </td>
                <td class="px-4 py-3">
                  <Badge :tone="statusTone(order.status)" dot>
                    {{ enumLabel('orderStatus', order.status) }}
                  </Badge>
                </td>
                <td class="hidden px-4 py-3 text-end text-fg tabular 2xl:table-cell">
                  {{ order.work_orders_count ?? 0 }}
                </td>
                <td v-if="userRole === 'Production Manager'" class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('productionOrders.edit')" size="sm" @click="openEditPopup(order)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton :label="t('productionOrders.delete')" size="sm" @click="deleteOrder(order.id)">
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
          :title="
            searchQuery ? t('productionOrders.emptyMatchTitle') : t('productionOrders.emptyTitle')
          "
          :description="
            searchQuery ? t('productionOrders.emptyMatchHint') : t('productionOrders.emptyHint')
          "
        >
          <Button v-if="searchQuery" variant="secondary" size="sm" @click="searchQuery = ''">
            {{ t('productionOrders.clearSearch') }}
          </Button>
          <Button
            v-else-if="userRole === 'Production Manager'"
            size="sm"
            @click="showCreateProductionOrdersPopup = true"
          >
            {{ t('productionOrders.create') }}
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
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="order.order_name" :ar="order.order_name_ar" />
                </p>
                <p class="mt-0.5 font-mono text-xs text-fg-subtle">#{{ order.id }}</p>
              </div>
              <Badge :tone="statusTone(order.status)" dot>
                {{ enumLabel('orderStatus', order.status) }}
              </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('productionOrders.columns.product') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ getProductName(order.product) }}
                </dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('productionOrders.fields.quantity') }}</dt>
                <dd class="tabular mt-0.5 font-medium text-fg">{{ order.quantity }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('productionOrders.fields.startDate') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.start_date) }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('productionOrders.fields.endDate') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ formatDate(order.end_date) }}</dd>
              </div>
            </dl>

            <div class="mt-3 flex items-center justify-between gap-3">
              <div class="flex items-center gap-2">
                <Badge :tone="priorityTone(order.priority)">
                  {{ enumLabel('priority', order.priority) }}
                </Badge>
                <span class="text-xs text-fg-subtle">
                  {{
                    t(
                      'productionOrders.workOrderCount',
                      { count: order.work_orders_count ?? 0 },
                      order.work_orders_count ?? 0,
                    )
                  }}
                </span>
              </div>

              <div v-if="userRole === 'Production Manager'" class="flex items-center gap-1">
                <IconButton
                  :label="t('productionOrders.edit')"
                  size="sm"
                  @click="openEditPopup(order)"
                >
                  <Pencil class="size-4" aria-hidden="true" />
                </IconButton>
                <IconButton
                  :label="t('productionOrders.delete')"
                  size="sm"
                  @click="deleteOrder(order.id)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create Order Popup -->
    <Popup
      :title="t('productionOrders.createTitle')"
      :visible="showCreateProductionOrdersPopup"
      @update:visible="(value: boolean) => (showCreateProductionOrdersPopup = value)"
    >
      <form class="space-y-5" @submit.prevent="submitOrder">
        <section>
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.details') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <BilingualField
              v-model="orderName"
              :ar="orderNameAr"
              :label="t('productionOrders.fields.orderName')"
              required
              :placeholder="t('productionOrders.placeholders.orderName')"
            />
            <Field :label="t('productionOrders.fields.priority')" html-for="create-order-priority">
              <select
                id="create-order-priority"
                v-model="priority"
                :class="controlClasses"
                required
              >
                <option value="High">{{ enumLabel('priority', 'High') }}</option>
                <option value="Low">{{ enumLabel('priority', 'Low') }}</option>
              </select>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.product') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field
              :label="t('productionOrders.fields.product')"
              html-for="create-order-product"
              :hint="products.length ? undefined : t('productionOrders.placeholders.noProducts')"
            >
              <select
                id="create-order-product"
                v-model="productId"
                :class="controlClasses"
                required
              >
                <option v-for="product in products" :key="product.id" :value="product.id">
                  {{ pickLocalized(product.name, product.name_ar) }}
                </option>
              </select>
            </Field>

            <Field :label="t('productionOrders.fields.quantity')" html-for="create-order-quantity">
              <div class="flex items-center gap-2">
                <IconButton
                  :label="t('productionOrders.actions.decreaseQuantity')"
                  variant="outline"
                  @click="decreaseQty"
                >
                  <Minus class="size-4" aria-hidden="true" />
                </IconButton>
                <input
                  id="create-order-quantity"
                  :value="quantity"
                  type="number"
                  readonly
                  class="tabular h-11 w-16 rounded-control border border-line-strong bg-surface-muted text-center text-sm font-semibold text-fg"
                />
                <IconButton
                  :label="t('productionOrders.actions.increaseQuantity')"
                  variant="outline"
                  @click="increaseQty"
                >
                  <Plus class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.parameters') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field :label="t('productionOrders.fields.startDate')" html-for="create-order-start">
              <input
                id="create-order-start"
                v-model="startDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field :label="t('productionOrders.fields.endDate')" html-for="create-order-end">
              <input
                id="create-order-end"
                v-model="endDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field :label="t('productionOrders.fields.productionLine')" html-for="create-order-line">
              <select
                id="create-order-line"
                v-model="productionLine"
                :class="controlClasses"
                required
              >
                <option :value="null" disabled>{{ t('productionOrders.placeholders.selectLine') }}</option>
                <option v-for="line in productionLines" :key="line.id" :value="line.id">
                  {{ pickLocalized(line.line_name, line.line_name_ar)
                  }}{{
                    line.capacity_limit
                      ? ` (${t('productionOrders.placeholders.capacity', { capacity: line.capacity_limit })})`
                      : ''
                  }}
                </option>
              </select>
            </Field>
            <Field :label="t('productionOrders.fields.status')" html-for="create-order-status">
              <select id="create-order-status" v-model="status" :class="controlClasses" required>
                <option value="Pending">{{ enumLabel('orderStatus', 'Pending') }}</option>
                <option value="In Progress">{{ enumLabel('orderStatus', 'In Progress') }}</option>
                <option value="Cancelled">{{ enumLabel('orderStatus', 'Cancelled') }}</option>
              </select>
            </Field>
          </div>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showCreateProductionOrdersPopup = false">
            {{ t('productionOrders.cancel') }}
          </Button>
          <Button @click="submitOrder">{{ t('productionOrders.submit') }}</Button>
        </div>
      </template>
    </Popup>

    <!-- Edit Order Popup -->
    <Popup
      :title="t('productionOrders.editTitle')"
      :visible="showEditProductionOrdersPopup"
      @update:visible="(value: boolean) => (showEditProductionOrdersPopup = value)"
    >
      <form class="space-y-5" @submit.prevent="editOrder">
        <section>
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.details') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <BilingualField
              v-model="orderName"
              :ar="orderNameAr"
              :label="t('productionOrders.fields.orderName')"
              required
              :placeholder="t('productionOrders.placeholders.orderName')"
            />
            <Field :label="t('productionOrders.fields.priority')" html-for="edit-order-priority">
              <select id="edit-order-priority" v-model="priority" :class="controlClasses" required>
                <option value="High">{{ enumLabel('priority', 'High') }}</option>
                <option value="Low">{{ enumLabel('priority', 'Low') }}</option>
              </select>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.product') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field :label="t('productionOrders.fields.product')" html-for="edit-order-product">
              <select id="edit-order-product" v-model="productId" :class="controlClasses" required>
                <option v-for="product in products" :key="product.id" :value="product.id">
                  {{ pickLocalized(product.name, product.name_ar) }}
                </option>
              </select>
            </Field>

            <Field :label="t('productionOrders.fields.quantity')" html-for="edit-order-quantity">
              <div class="flex items-center gap-2">
                <IconButton
                  :label="t('productionOrders.actions.decreaseQuantity')"
                  variant="outline"
                  @click="decreaseQty"
                >
                  <Minus class="size-4" aria-hidden="true" />
                </IconButton>
                <input
                  id="edit-order-quantity"
                  :value="quantity"
                  type="number"
                  readonly
                  class="tabular h-11 w-16 rounded-control border border-line-strong bg-surface-muted text-center text-sm font-semibold text-fg"
                />
                <IconButton
                  :label="t('productionOrders.actions.increaseQuantity')"
                  variant="outline"
                  @click="increaseQty"
                >
                  <Plus class="size-4" aria-hidden="true" />
                </IconButton>
              </div>
            </Field>
          </div>
        </section>

        <section class="border-t border-line pt-4">
          <h3 class="text-sm font-semibold text-fg">
            {{ t('productionOrders.sections.parameters') }}
          </h3>
          <div class="mt-3 grid gap-4 sm:grid-cols-2">
            <Field :label="t('productionOrders.fields.startDate')" html-for="edit-order-start">
              <input
                id="edit-order-start"
                v-model="startDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field :label="t('productionOrders.fields.endDate')" html-for="edit-order-end">
              <input
                id="edit-order-end"
                v-model="endDate"
                type="datetime-local"
                :class="controlClasses"
                required
              />
            </Field>
            <Field :label="t('productionOrders.fields.productionLine')" html-for="edit-order-line">
              <select id="edit-order-line" v-model="productionLine" :class="controlClasses" required>
                <option :value="null" disabled>
                  {{ t('productionOrders.placeholders.selectLine') }}
                </option>
                <option v-for="line in productionLines" :key="line.id" :value="line.id">
                  {{ pickLocalized(line.line_name, line.line_name_ar)
                  }}{{
                    line.capacity_limit
                      ? ` (${t('productionOrders.placeholders.capacity', { capacity: line.capacity_limit })})`
                      : ''
                  }}
                </option>
              </select>
            </Field>
            <Field :label="t('productionOrders.fields.status')" html-for="edit-order-status">
              <select id="edit-order-status" v-model="status" :class="controlClasses" required>
                <option value="Pending">{{ enumLabel('orderStatus', 'Pending') }}</option>
                <option value="In Progress">{{ enumLabel('orderStatus', 'In Progress') }}</option>
                <option value="Completed">{{ enumLabel('orderStatus', 'Completed') }}</option>
                <option value="Cancelled">{{ enumLabel('orderStatus', 'Cancelled') }}</option>
              </select>
            </Field>
          </div>
        </section>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" @click="showEditProductionOrdersPopup = false">
            {{ t('productionOrders.cancel') }}
          </Button>
          <Button @click="editOrder">{{ t('productionOrders.saveChanges') }}</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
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
import BilingualField from '@/ui/BilingualField.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { dateTime: formatDate } = useFormatters()

const API_BASE_URL = `${baseApiUrl}/`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface Order {
  id: number
  order_name: string
  order_name_ar?: string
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
  name_ar?: string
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
const orderNameAr = ref('')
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
  orderNameAr.value = ''
  priority.value = 'High'
  productId.value = products.value[0]?.id || 1
  quantity.value = 1
  startDate.value = ''
  endDate.value = ''
  productionLine.value = 1
  status.value = 'Pending'
}

const getProductName = (productId: number) => {
  const product = products.value.find((p) => p.id === productId)
  return product
    ? pickLocalized(product.name, product.name_ar)
    : t('productionOrders.unknownProduct')
}

// Fetch all production orders
const fetchOrders = async () => {
  ordersLoading.value = true
  try {
    const response = await axios.get(`${API_BASE_URL}production-orders/`)
    orders.value = response.data
  } catch (error) {
    toast.error(t('productionOrders.loadFailed'))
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
      order_name_ar: orderNameAr.value,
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
    toast.success(
      t('productionOrders.created'),
      pickLocalized(newOrder.order_name, newOrder.order_name_ar),
    )
    showCreateProductionOrdersPopup.value = false
    resetCreateForm()
  } catch (error) {
    toast.error(t('productionOrders.createFailed'))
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
    toast.error(t('productionOrders.linesFailed'))
  }
}

const editOrder = async () => {
  if (selectedOrderId.value) {
    try {
      const updatedOrder = {
        order_name: orderName.value,
        order_name_ar: orderNameAr.value,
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

      toast.success(
        t('productionOrders.updated'),
        pickLocalized(updatedOrder.order_name, updatedOrder.order_name_ar),
      )
      showEditProductionOrdersPopup.value = false
      resetCreateForm()
    } catch (error) {
      toast.error(t('productionOrders.updateFailed'))
      console.error('Error updating production order:', error)
    }
  }
}

// Delete a production order
const deleteOrder = async (id: number) => {
  const confirmed = await confirmAction({
    title: t('productionOrders.deleteTitle'),
    message: t('productionOrders.deleteMessage'),
    confirmLabel: t('productionOrders.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = orders.value.findIndex((order) => order.id === id)
  if (index === -1) return
  const removed = orders.value[index]
  orders.value.splice(index, 1) // optimistic removal
  try {
    await axios.delete(`${API_BASE_URL}production-orders/${id}/`)
    toast.success(t('productionOrders.deleted'))
  } catch (error) {
    orders.value.splice(index, 0, removed) // rollback on failure
    toast.error(t('productionOrders.deleteFailed'), t('productionOrders.retryHint'))
    console.error('Error deleting production order:', error)
  }
}

// Open the edit popup and populate the form with the selected order's data
const openEditPopup = (order: Order) => {
  selectedOrderId.value = order.id
  orderName.value = order.order_name
  orderNameAr.value = order.order_name_ar ?? ''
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

