<template>
  <section class="rounded-card border border-line bg-surface-muted/60 p-4">
    <div class="flex items-center gap-2">
      <BookOpen class="size-4 text-fg-subtle" aria-hidden="true" />
      <h3 class="text-sm font-semibold text-fg">Work instruction</h3>
    </div>

    <template v-if="title">
      <p class="mt-2 text-sm font-medium text-fg">{{ title }}</p>

      <ol v-if="steps.length" class="mt-3 space-y-2">
        <li v-for="(step, index) in steps" :key="index" class="flex gap-2 text-sm text-fg-muted">
          <span
            class="tabular mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-surface text-xs font-semibold text-fg-muted ring-1 ring-line"
            aria-hidden="true"
          >
            {{ index + 1 }}
          </span>
          <span class="min-w-0 break-words">{{ step }}</span>
        </li>
      </ol>
      <p v-else class="mt-2 text-sm text-fg-subtle">No steps recorded for this instruction.</p>

      <dl class="mt-4 space-y-3 border-t border-line pt-3">
        <div>
          <dt class="text-xs text-fg-subtle">Tools required</dt>
          <dd class="mt-0.5 text-sm text-fg">{{ tools || '—' }}</dd>
        </div>
        <div>
          <dt class="text-xs text-fg-subtle">Materials required</dt>
          <dd class="mt-0.5 text-sm text-fg">{{ materials || '—' }}</dd>
        </div>
      </dl>
    </template>

    <p v-else class="mt-2 text-sm text-fg-subtle">
      Select a work instruction to preview its steps.
    </p>

    <div class="mt-4 border-t border-line pt-3">
      <p class="text-xs text-fg-subtle">Linked production order</p>
      <p class="mt-0.5 truncate text-sm text-fg">{{ orderName }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { BookOpen } from '@lucide/vue'

withDefaults(
  defineProps<{
    title?: string | null
    steps: string[]
    tools?: string
    materials?: string
    orderName: string
  }>(),
  { title: null, tools: '', materials: '' },
)
</script>
