<template>
  <div>
    <PageHeader
      eyebrow="Quality"
      title="Reports"
      description="Review reported issues and the quality metrics raised from the shop floor."
    />

    <div class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <ReportedIssuesPopup embedded :show-reported-issues-popup="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import PageHeader from '@/layouts/PageHeader.vue'

const ReportedIssuesPopup = defineAsyncComponent(
  () => import('@/components/ReportedIssuesPopup.vue'),
)
</script>
