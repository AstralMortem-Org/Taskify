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

const sections = computed(() => dueSections(cards.value ?? []))
</script>

<template>
  <div class="mx-auto max-w-5xl">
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
          class="mb-2 text-lg font-semibold"
          :class="{ 'text-error': section.key === 'overdue' }"
        >
          {{ t(`myWork.${section.key}`) }}
        </h2>
        <ul class="flex flex-col divide-y divide-default">
          <li
            v-for="card in section.cards"
            :key="card.id"
          >
            <TaskRow :card="card" />
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>
