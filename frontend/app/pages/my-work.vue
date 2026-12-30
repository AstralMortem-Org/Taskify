<script setup lang="ts">
import type { FoundCard } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'My work' })

const api = useApi()
const cards = ref<FoundCard[] | null>(null)
const attempt = useErrorToast()

onMounted(() => attempt(async () => {
  cards.value = await api<FoundCard[]>('/cards', { query: { my_open: true, limit: 200 } })
}))

const sections = computed(() => {
  const now = Date.now()
  const week = now + 7 * 24 * 60 * 60 * 1000
  const due = (card: FoundCard) => card.due_date ? new Date(card.due_date).getTime() : Infinity
  const between = (from: number, to: number) => (cards.value ?? []).filter(card => due(card) >= from && due(card) < to)
  return [
    { label: 'Overdue', cards: between(-Infinity, now) },
    { label: 'Due within a week', cards: between(now, week) },
    { label: 'Later', cards: between(week, Infinity) },
    { label: 'No due date', cards: (cards.value ?? []).filter(card => !card.due_date) }
  ].filter(section => section.cards.length)
})
</script>

<template>
  <UCard class="rounded-4xl">
    <h1 class="mb-6 border-b border-default pb-4 text-2xl font-bold">
      My work
    </h1>
    <USkeleton
      v-if="!cards"
      class="h-40"
    />
    <UEmpty
      v-else-if="!cards.length"
      variant="naked"
      icon="i-lucide-circle-check"
      title="Nothing is assigned to you"
      description="Open cards assigned to you on any board appear here."
    />
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <section
        v-for="section in sections"
        :key="section.label"
      >
        <h2
          class="mb-2 text-lg font-bold"
          :class="{ 'text-error': section.label === 'Overdue' }"
        >
          {{ section.label }}
        </h2>
        <ul class="flex flex-col divide-y divide-default">
          <li
            v-for="card in section.cards"
            :key="card.id"
          >
            <NuxtLink
              :to="cardLink(card)"
              class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-md p-2 outline-primary hover:bg-elevated focus-visible:outline-2"
            >
              <UIcon
                :name="cardTypes[card.type].icon"
                :class="cardTypes[card.type].color"
                :aria-label="cardTypes[card.type].label"
              />
              <span class="text-sm text-muted">{{ card.board_key }}-{{ card.number }}</span>
              <span class="min-w-40 flex-1 font-medium wrap-anywhere">{{ card.title }}</span>
              <span class="text-sm text-muted">{{ card.board_title }} · {{ card.list_title }}</span>
              <span
                v-if="card.due_date"
                class="text-sm text-muted"
              >{{ formatMoment(card.due_date) }}</span>
              <UIcon
                :name="cardPriorities[card.priority].icon"
                :class="cardPriorities[card.priority].color"
                :aria-label="`Priority: ${cardPriorities[card.priority].label}`"
              />
            </NuxtLink>
          </li>
        </ul>
      </section>
    </div>
  </UCard>
</template>
