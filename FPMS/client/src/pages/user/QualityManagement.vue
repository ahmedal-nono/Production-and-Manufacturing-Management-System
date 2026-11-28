<template>
  <div>
    <PageHeader :title="t('qualityPage.title')" :description="t('qualityPage.description')" />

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
import { useI18n } from 'vue-i18n'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import { useUserStore } from '@/stores/user'
import type { TabItem } from '@/ui/tabs'

const { t } = useI18n()
const userStore = useUserStore()

/** Execution records quality; production only sees rework requests. */
const canInspect = computed(() =>
  ['Admin', 'Quality Control Manager', 'Quality Control Inspector'].includes(
    userStore.user?.role ?? '',
  ),
)

const allTabs = computed<TabItem[]>(() => [
  { label: t('qualityPage.tabs.inspections'), value: 'inspections' },
  { label: t('qualityPage.tabs.rework'), value: 'rework' },
])

const visibleTabs = computed(() =>
  canInspect.value
    ? allTabs.value
    : allTabs.value.filter((tab) => tab.value !== 'inspections'),
)

const { current, setTab } = useTabQuery(
  allTabs.value.map((tab) => tab.value!),
  canInspect.value ? 'inspections' : 'rework',
)

const effectiveTab = computed(() =>
  current.value === 'inspections' && !canInspect.value ? 'rework' : current.value,
)

const QualityInspectionPopup = defineAsyncComponent(
  () => import('@/components/QualityInspectionPopup.vue'),
)
const ReworkPopup = defineAsyncComponent(() => import('@/components/ReworkPopup.vue'))
</script>
