<template>
  <div>
    <PageHeader :title="t('reportsPage.title')" :description="t('reportsPage.description')" />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <ProductionInsights v-if="current === 'performance'" />
      <ReportedIssuesPopup v-else embedded :show-reported-issues-popup="true" />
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

const TAB_VALUES = ['performance', 'issues'] as const
const { current, setTab } = useTabQuery([...TAB_VALUES], 'performance')

const tabs = computed<TabItem[]>(() => [
  { label: t('reportsPage.tabs.performance'), value: 'performance' },
  { label: t('reportsPage.tabs.issues'), value: 'issues' },
])

const ProductionInsights = defineAsyncComponent(
  () => import('@/components/ProductionInsights.vue'),
)
const ReportedIssuesPopup = defineAsyncComponent(
  () => import('@/components/ReportedIssuesPopup.vue'),
)
</script>
