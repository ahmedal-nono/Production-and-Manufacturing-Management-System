<template>
  <div>
    <PageHeader
      eyebrow="Quality"
      title="Quality"
      description="Inspect output, log defects and manage rework requests."
    />

    <Tabs :items="visibleTabs" :model-value="effectiveTab" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <QualityInspectionPopup
        v-if="effectiveTab === 'inspections'"
        embedded
        :show-quality-inspection-popup="true"
      />
      <ReworkPopup v-else embedded :show-rework-popup="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import { useUserStore } from '@/stores/user'
import type { TabItem } from '@/ui/tabs'

const userStore = useUserStore()
const isProductionManager = computed(() => userStore.user?.role === 'Production Manager')

const allTabs: TabItem[] = [
  { label: 'Inspections', value: 'inspections' },
  { label: 'Rework', value: 'rework' },
]

const visibleTabs = computed(() =>
  isProductionManager.value ? allTabs : allTabs.filter((tab) => tab.value !== 'inspections'),
)

const { current, setTab } = useTabQuery(
  allTabs.map((tab) => tab.value!),
  isProductionManager.value ? 'inspections' : 'rework',
)

const effectiveTab = computed(() =>
  current.value === 'inspections' && !isProductionManager.value ? 'rework' : current.value,
)

const QualityInspectionPopup = defineAsyncComponent(
  () => import('@/components/QualityInspectionPopup.vue'),
)
const ReworkPopup = defineAsyncComponent(() => import('@/components/ReworkPopup.vue'))
</script>
