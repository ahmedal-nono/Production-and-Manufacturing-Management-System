<template>
  <Badge :tone="tone">{{ level }}</Badge>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import Badge from '@/ui/Badge.vue'

const props = defineProps<{ level: string }>()

type Tone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

const TONES: Record<string, Tone> = {
  L0: 'neutral',
  L1: 'info',
  L2: 'accent',
  L3: 'warning',
  L4: 'success',
}

const tone = computed<Tone>(() => TONES[props.level] ?? 'neutral')
</script>
