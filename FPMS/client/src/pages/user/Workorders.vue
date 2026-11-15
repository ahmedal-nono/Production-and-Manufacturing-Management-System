<template>
  <div>
    <PageHeader
      eyebrow="Operations"
      title="Workorders"
      description="Work orders, job cards and the instructions operators follow on the floor."
    />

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
import { defineAsyncComponent } from 'vue'
import PageHeader from '@/layouts/PageHeader.vue'
import Tabs from '@/ui/Tabs.vue'
import { useTabQuery } from '@/composables/useTabQuery'
import type { TabItem } from '@/ui/tabs'

const tabs: TabItem[] = [
  { label: 'Work orders', value: 'work-orders' },
  { label: 'Job cards', value: 'job-cards' },
  { label: 'Instructions', value: 'instructions' },
]

const { current, setTab } = useTabQuery(
  tabs.map((tab) => tab.value!),
  'work-orders',
)

const WorkordersPopup = defineAsyncComponent(
  () => import('@/components/WorkordersPopup.vue'),
)
const JobCardsPopup = defineAsyncComponent(() => import('@/components/JobCardsPopup.vue'))
const WorkinstructionPopup = defineAsyncComponent(
  () => import('@/components/WorkinstructionPopup.vue'),
)
</script>
