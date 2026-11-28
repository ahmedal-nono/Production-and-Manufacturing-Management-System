<template>
  <div>
    <PageHeader :title="t('productionPage.title')" :description="t('productionPage.description')" />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <ProductionSchedulePopup
        v-if="current === 'schedule'"
        embedded
        :show-production-schedule-popup="true"
      />
      <CapacityOverview v-else-if="current === 'capacity'" />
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
import { computed, defineAsyncComponent } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()

const TAB_VALUES = ['schedule', 'capacity', 'orders', 'products', 'lines', 'workflows', 'boms'] as const

const tabs = computed<TabItem[]>(() => [
  { label: t('productionPage.tabs.schedule'), value: 'schedule' },
  { label: t('productionPage.tabs.capacity'), value: 'capacity' },
  { label: t('productionPage.tabs.orders'), value: 'orders' },
  { label: t('productionPage.tabs.products'), value: 'products' },
  { label: t('productionPage.tabs.lines'), value: 'lines' },
  { label: t('productionPage.tabs.workflows'), value: 'workflows' },
  { label: t('productionPage.tabs.boms'), value: 'boms' },
])

const { current, setTab } = useTabQuery([...TAB_VALUES], 'schedule')

const ProductionSchedulePopup = defineAsyncComponent(
  () => import('@/components/ProductionSchedulePopup.vue'),
)
const CapacityOverview = defineAsyncComponent(
  () => import('@/components/CapacityOverview.vue'),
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
