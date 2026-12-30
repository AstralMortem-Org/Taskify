<script setup lang="ts">
defineProps<{ title: string, icon: string }>()
</script>

<template>
  <section
    class="flex flex-col gap-2"
    :aria-label="title"
  >
    <div class="flex min-h-7 items-center gap-2">
      <UIcon
        :name="icon"
        class="size-4 shrink-0 text-muted"
      />
      <h3 class="mr-auto font-semibold">
        {{ title }}
      </h3>
      <slot name="side" />
    </div>
    <slot />
  </section>
</template>
