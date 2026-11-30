<template>
  <div>
    <PageHeader :title="t('inventory.title')" :description="t('inventory.description')" />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <InventoryStock v-if="current === 'stock'" />
      <InventoryMovements v-else-if="current === 'movements'" />
      <InventoryMaterials v-else-if="current === 'materials'" />
      <InventoryWarehouses v-else-if="current === 'warehouses'" />
      <InventoryRequirements v-else-if="current === 'requirements'" />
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

const TAB_VALUES = ['stock', 'movements', 'materials', 'warehouses', 'requirements'] as const
const { current, setTab } = useTabQuery([...TAB_VALUES], 'stock')

const tabs = computed<TabItem[]>(() => [
  { label: t('inventory.tabs.stock'), value: 'stock' },
  { label: t('inventory.tabs.movements'), value: 'movements' },
  { label: t('inventory.tabs.materials'), value: 'materials' },
  { label: t('inventory.tabs.warehouses'), value: 'warehouses' },
  { label: t('inventory.tabs.requirements'), value: 'requirements' },
])

const InventoryStock = defineAsyncComponent(
  () => import('@/components/InventoryStock.vue'),
)
const InventoryMovements = defineAsyncComponent(
  () => import('@/components/InventoryMovements.vue'),
)
const InventoryMaterials = defineAsyncComponent(
  () => import('@/components/InventoryMaterials.vue'),
)
const InventoryWarehouses = defineAsyncComponent(
  () => import('@/components/InventoryWarehouses.vue'),
)
const InventoryRequirements = defineAsyncComponent(
  () => import('@/components/InventoryRequirements.vue'),
)
</script>
