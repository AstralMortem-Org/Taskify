<script setup lang="ts">
// An icon with a tooltip. Takes the colour of the text around it, which differs from board to board.
defineProps<{ label: string, icon: string }>()
</script>

<template>
  <UTooltip :text="label">
    <UButton
      :icon="icon"
      color="neutral"
      variant="link"
      class="text-inherit"
      :aria-label="label"
    />
  </UTooltip>
</template>
