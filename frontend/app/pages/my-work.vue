<script setup lang="ts">
import type { FoundCard } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('myWork.title') })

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
    { key: 'overdue', cards: between(-Infinity, now) },
    { key: 'week', cards: between(now, week) },
    { key: 'later', cards: between(week, Infinity) },
    { key: 'undated', cards: (cards.value ?? []).filter(card => !card.due_date) }
  ].filter(section => section.cards.length)
})
</script>

<template>
  <UCard class="max-w-5xl">
    <UPageHeader :title="t('myWork.title')" />
    <USkeleton
      v-if="!cards"
      class="h-40"
    />
    <UEmpty
      v-else-if="!cards.length"
      variant="naked"
      icon="i-lucide-circle-check"
      :title="t('myWork.empty')"
      :description="t('myWork.emptyText')"
    />
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <section
        v-for="section in sections"
        :key="section.key"
      >
        <h2
          class="mb-2 text-lg font-bold"
          :class="{ 'text-error': section.key === 'overdue' }"
        >
          {{ t(`myWork.${section.key}`) }}
        </h2>
        <ul class="flex flex-col divide-y divide-default">
          <li
            v-for="card in section.cards"
            :key="card.id"
          >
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
          </li>
        </ul>
      </section>
    </div>
  </UCard>
</template>
