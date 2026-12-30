<script setup lang="ts">
// What the columns of a board lie on: its background, if it has one.
const { board } = defineProps<{ board: { background: string | null, background_url: string | null } }>()
const isPainted = computed(() => !!(board.background || board.background_url))
</script>

<template>
  <div
    class="relative isolate"
    :class="{ 'on-paint p-3': isPainted }"
  >
    <div
      v-if="isPainted"
      class="absolute inset-0 -z-10 overflow-clip rounded-xl"
    >
      <!-- No taller than the window, or an image would be blown up behind a long board. -->
      <div
        v-bind="paint(board)"
        class="sticky top-0 h-dvh max-h-full"
      />
    </div>
    <slot />
  </div>
</template>
