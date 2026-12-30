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
    id: 'pages',
    label: t('search.goTo'),
    items: [
      { label: t('nav.home'), icon: 'i-lucide-house', to: '/' },
      { label: t('myWork.title'), icon: 'i-lucide-circle-user', to: '/my-work' },
      { label: t('ai.title'), icon: 'i-lucide-sparkles', to: '/automation' }
    ]
  },
  {
    id: 'cards',
    label: t('search.cards'),
    ignoreFilter: true, // the server has done it
    items: cards.value.map((card): CommandPaletteItem => ({
      label: card.title,
      prefix: `${card.board_key}-${card.number}`,
      suffix: `${card.board_title} · ${card.is_archived ? t('search.archived') : card.list_title}`,
      icon: cardTypes[card.type].icon,
      to: cardLink(card)
    }))
  },
  {
    id: 'boards',
    label: t('nav.boards'),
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
    :title="t('search.title')"
    :description="t('search.description')"
  >
    <UButton
      icon="i-lucide-search"
      color="neutral"
      variant="outline"
      class="text-muted sm:w-72"
      :aria-label="t('search.title')"
    >
      <span class="hidden flex-1 text-left font-normal sm:inline">{{ t('search.prompt') }}</span>
      <span class="hidden items-center gap-0.5 sm:flex">
        <UKbd value="meta" />
        <UKbd value="K" />
      </span>
    </UButton>
    <template #content>
      <UCommandPalette
        v-model:search-term="term"
        :groups="groups"
        :loading="loading"
        :placeholder="t('search.placeholder')"
        close
        class="h-96"
        @update:open="close"
        @update:model-value="close"
      />
    </template>
  </UModal>
</template>
