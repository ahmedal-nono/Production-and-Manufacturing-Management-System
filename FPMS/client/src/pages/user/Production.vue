<template>
  <div>
    <PageHeader
      eyebrow="Operations"
      title="Production"
      description="Schedule orders and maintain the products, lines, workflows and BOMs behind them."
    />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <ProductionSchedulePopup
        v-if="current === 'schedule'"
        embedded
        :show-production-schedule-popup="true"
      />
      <ProductionOrdersPopup
        v-else-if="current === 'orders'"
        embedded
        :show-production-orders-popup="true"
      />
      <ProductsPopup v-else-if="current === 'products'" embedded :show-products-popup="true" />
      <ProductionLinesPopup
        v-else-if="current === 'lines'"
        embedded
        :show-production-lines-popup="true"
      />
      <WorkflowPopup v-else-if="current === 'workflows'" embedded :show-workflows-popup="true" />
      <BOMsPopup v-else-if="current === 'boms'" embedded :show-b-o-ms-popup="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import type { TabItem } from '@/ui/tabs'

const tabs: TabItem[] = [
  { label: 'Schedule', value: 'schedule' },
  { label: 'Orders', value: 'orders' },
  { label: 'Products', value: 'products' },
  { label: 'Lines', value: 'lines' },
  { label: 'Workflows', value: 'workflows' },
  { label: 'BOMs', value: 'boms' },
]

const { current, setTab } = useTabQuery(
  tabs.map((tab) => tab.value!),
  'schedule',
)

const ProductionSchedulePopup = defineAsyncComponent(
  () => import('@/components/ProductionSchedulePopup.vue'),
)
const ProductionOrdersPopup = defineAsyncComponent(
  () => import('@/components/ProductionOrdersPopup.vue'),
)
const ProductsPopup = defineAsyncComponent(() => import('@/components/ProductsPopup.vue'))
const ProductionLinesPopup = defineAsyncComponent(
  () => import('@/components/ProductionLinesPopup.vue'),
)
const WorkflowPopup = defineAsyncComponent(() => import('@/components/WorkflowPopup.vue'))
const BOMsPopup = defineAsyncComponent(() => import('@/components/BOMsPopup.vue'))
</script>
