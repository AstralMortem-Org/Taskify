<script setup lang="ts">
import type { Card, LinkKind } from '~/types/api'

const props = defineProps<{ card: Card, boardKey: string }>()
const { detail, addLink, removeLink } = useCard()
const { board, canEdit } = useBoard()
const api = useApi()
const attempt = useErrorToast()
const route = useRoute()

const relations = (['blocks', 'relates', 'duplicates'] as LinkKind[]).flatMap(kind =>
  (kind === 'relates' ? [true] : [true, false]).map(isSource => ({ value: `${kind}:${isSource}`, label: describeLink(kind, isSource) })))
const relation = ref('blocks:true')
const other = ref<string>()
const adding = ref(false)
const candidates = ref<Card[] | null>(null)
const items = computed(() => (candidates.value ?? [])
  .filter(card => card.id !== props.card.id)
  .map(card => ({ value: card.id, label: `${props.boardKey}-${card.number} ${card.title}` })))

function loadCandidates(isOpen: boolean) {
  if (isOpen) attempt(async () => {
    candidates.value = await api<Card[]>(`/boards/${board.value!.id}/plan`)
  })
}

async function add() {
  const id = other.value
  const [kind, isSource] = relation.value.split(':') as [LinkKind, string]
  if (id && await attempt(() => addLink(props.card, kind, isSource === 'true', id))) {
    other.value = undefined
    adding.value = false
  }
}
</script>

<template>
  <TaskSection
    v-if="detail && (detail.links.length || canEdit)"
    :title="t('links.title')"
    icon="i-lucide-link-2"
  >
    <template #side>
      <UButton
        v-if="canEdit"
        :label="t('links.new')"
        icon="i-lucide-plus"
        color="neutral"
        variant="outline"
        size="sm"
        :aria-expanded="adding"
        @click="adding = !adding"
      />
    </template>
    <ul
      v-if="detail.links.length"
      class="flex flex-col gap-1"
    >
      <li
        v-for="link in detail.links"
        :key="link.id"
        class="flex items-center gap-2 text-sm"
      >
        <span class="shrink-0">{{ describeLink(link.kind, link.is_source) }}</span>
        <TaskBrief
          :card="link.card"
          :board-key="boardKey"
          :to="{ query: { ...route.query, card: link.card.number } }"
          class="flex-1"
        />
        <UButton
          v-if="canEdit"
          icon="i-lucide-x"
          color="neutral"
          variant="ghost"
          size="sm"
          :aria-label="t('links.remove', { name: link.card.title })"
          @click="attempt(() => removeLink(card, link))"
        />
      </li>
    </ul>
    <form
      v-if="adding"
      class="flex flex-wrap gap-2"
      @submit.prevent="add"
    >
      <USelect
        v-model="relation"
        :items="relations"
        :aria-label="t('links.kind')"
        class="min-w-40"
      />
      <USelectMenu
        v-model="other"
        :items="items"
        value-key="value"
        :loading="!candidates"
        :placeholder="t('links.choose')"
        :aria-label="t('links.card')"
        class="min-w-40 flex-1"
        @update:open="loadCandidates"
      />
      <UButton
        type="submit"
        :label="t('links.add')"
        color="neutral"
        variant="outline"
        :disabled="!other"
      />
    </form>
  </TaskSection>
</template>
