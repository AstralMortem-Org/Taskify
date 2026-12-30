<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'
import type { CardBrief } from '~/types/api'

defineProps<{ card: CardBrief, boardKey: string, to: RouteLocationRaw }>()
</script>

<template>
  <NuxtLink
    :to="to"
    class="flex min-w-0 items-center gap-2 rounded px-1 py-0.5 text-sm outline-primary hover:bg-elevated focus-visible:outline-2"
  >
    <UIcon
      :name="cardTypes[card.type].icon"
      class="shrink-0"
      :class="cardTypes[card.type].color"
      :aria-label="cardTypes[card.type].label"
    />
    <span class="shrink-0 text-muted">{{ boardKey }}-{{ card.number }}</span>
    <span
      class="truncate"
      :class="{ 'text-muted line-through': card.is_completed }"
    >{{ card.title }}</span>
  </NuxtLink>
</template>
