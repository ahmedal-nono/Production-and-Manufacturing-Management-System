<template>
  <div>
    <PageHeader :title="t('reportsPage.title')" :description="t('reportsPage.description')" />

    <div class="rounded-card border border-line bg-surface p-3 shadow-card sm:p-5">
      <ReportedIssuesPopup embedded :show-reported-issues-popup="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/layouts/PageHeader.vue'

const { t } = useI18n()

const ReportedIssuesPopup = defineAsyncComponent(
  () => import('@/components/ReportedIssuesPopup.vue'),
)
</script>
