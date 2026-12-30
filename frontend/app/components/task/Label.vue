<script setup lang="ts">
import type { Label } from '~/types/api'

defineProps<{ label: Label }>()
</script>

<template>
  <span
    class="max-w-full truncate rounded-md px-1.5 text-xs/5 font-medium"
    :style="solid(label.color)"
  >{{ label.name }}</span>
</template>
