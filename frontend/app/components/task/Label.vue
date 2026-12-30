<script setup lang="ts">
import type { Label } from '~/types/api'

defineProps<{ label: Label }>()
</script>

<template>
  <span
    class="max-w-full truncate rounded-md px-1.5 text-xs/5 font-medium"
    :style="tint(label.color, 1)"
  >{{ label.name }}</span>
</template>
