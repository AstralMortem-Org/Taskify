<script setup lang="ts">
// In place of a board: a skeleton while it loads, or why it cannot be shown.
defineProps<{ error: string }>()
</script>

<template>
  <UCard class="rounded-4xl">
    <UEmpty
      v-if="error"
      variant="naked"
      icon="i-lucide-square-kanban"
      :title="error"
      description="It may have been deleted, or you no longer have access to it."
      :actions="[{ label: 'Go home', to: '/' }]"
    />
    <div
      v-else
      class="flex flex-col gap-6 py-4"
      aria-label="Loading board"
      aria-busy="true"
    >
      <USkeleton class="h-8 w-1/3" />
      <div class="flex flex-col gap-4 md:flex-row">
        <USkeleton
          v-for="i in 3"
          :key="i"
          class="h-48 w-full rounded-2xl md:w-56"
        />
      </div>
    </div>
  </UCard>
</template>
