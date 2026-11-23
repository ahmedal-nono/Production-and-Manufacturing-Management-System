<template>
  <div>
    <PageHeader :title="t('workordersPage.title')" :description="t('workordersPage.description')" />

    <Tabs :items="tabs" :model-value="current" @update:model-value="setTab" />

    <div class="mt-4 rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <WorkordersPopup
        v-if="current === 'work-orders'"
        embedded
        :show-workorders-popup="true"
      />
      <JobCardsPopup v-else-if="current === 'job-cards'" embedded :show-job-cards-popup="true" />
      <WorkinstructionPopup
        v-else-if="current === 'instructions'"
        embedded
        :show-workinstruction-popup="true"
      />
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

const TAB_VALUES = ['work-orders', 'job-cards', 'instructions'] as const

const tabs = computed<TabItem[]>(() => [
  { label: t('workordersPage.tabs.workOrders'), value: 'work-orders' },
  { label: t('workordersPage.tabs.jobCards'), value: 'job-cards' },
  { label: t('workordersPage.tabs.instructions'), value: 'instructions' },
])

const { current, setTab } = useTabQuery([...TAB_VALUES], 'work-orders')

const WorkordersPopup = defineAsyncComponent(
  () => import('@/components/WorkordersPopup.vue'),
)
const JobCardsPopup = defineAsyncComponent(() => import('@/components/JobCardsPopup.vue'))
const WorkinstructionPopup = defineAsyncComponent(
  () => import('@/components/WorkinstructionPopup.vue'),
)
</script>
