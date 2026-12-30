<script setup lang="ts">
import type { CommandPaletteItem } from '@nuxt/ui'
import type { FoundCard } from '~/types/api'

const api = useApi()
const { boards } = useBoards()
const open = ref(false)
const term = ref('')
const cards = ref<FoundCard[]>([])
const loading = ref(false)

defineShortcuts({
  meta_k: () => {
    open.value = !open.value
  }
})

watch(term, (text, _, onCleanup) => {
  let stale = false
  loading.value = !!text.trim()
  if (!loading.value) cards.value = []
  const timer = setTimeout(async () => {
    if (!text.trim()) return
    const found = await api<FoundCard[]>('/cards', { query: { search: text.trim(), limit: 20 } }).catch(() => [])
    if (stale) return
    cards.value = found
    loading.value = false
  }, 250)
  onCleanup(() => {
    stale = true
    clearTimeout(timer)
  })
})

const groups = computed(() => [
  {
    id: 'cards',
    label: 'Cards',
    ignoreFilter: true, // the server has done it
    items: cards.value.map((card): CommandPaletteItem => ({
      label: card.title,
      prefix: `${card.board_key}-${card.number}`,
      suffix: `${card.board_title} · ${card.is_archived ? 'Archived' : card.list_title}`,
      icon: cardTypes[card.type].icon,
      to: cardLink(card)
    }))
  },
  {
    id: 'boards',
    label: 'Boards',
    items: boards.value?.map((board): CommandPaletteItem => ({ label: board.title, icon: 'i-lucide-square-kanban', to: `/boards/${board.id}` })) ?? []
  }
])

function close() {
  open.value = false
  term.value = ''
}
</script>

<template>
  <UModal
    v-model:open="open"
    title="Search"
    description="Find cards and boards"
  >
    <UButton
      icon="i-lucide-search"
      color="neutral"
      variant="ghost"
      size="xl"
      class="text-inverted hover:text-default"
      aria-label="Search"
    />
    <template #content>
      <UCommandPalette
        v-model:search-term="term"
        :groups="groups"
        :loading="loading"
        placeholder="Search by words or a key such as ROAD-42"
        close
        class="h-96"
        @update:open="close"
        @update:model-value="close"
      />
    </template>
  </UModal>
</template>
