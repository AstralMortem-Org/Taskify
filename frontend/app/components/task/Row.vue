<script setup lang="ts">
import type { FoundCard } from '~/types/api'

defineProps<{ card: FoundCard }>()
</script>

<template>
  <NuxtLink
    :to="cardLink(card)"
    class="flex items-start gap-3 rounded-md p-2 outline-primary hover:bg-elevated focus-visible:outline-2"
  >
    <UIcon
      :name="cardTypes[card.type].icon"
      class="mt-1 shrink-0"
      :class="cardTypes[card.type].color"
      :aria-label="cardTypes[card.type].label"
    />
    <span class="flex min-w-0 flex-1 flex-col gap-x-3 sm:flex-row sm:items-baseline">
      <span class="flex-1 font-medium wrap-anywhere">{{ card.title }}</span>
      <span class="text-sm text-muted">{{ card.board_key }}-{{ card.number }} · {{ card.board_title }} · {{ card.list_title }}</span>
      <span
        v-if="card.due_date"
        class="text-sm text-muted"
      >{{ formatMoment(card.due_date) }}</span>
    </span>
    <UIcon
      :name="cardPriorities[card.priority].icon"
      class="mt-1 shrink-0"
      :class="cardPriorities[card.priority].color"
      :aria-label="t('card.priorityOf', { name: cardPriorities[card.priority].label })"
    />
  </NuxtLink>
</template>
