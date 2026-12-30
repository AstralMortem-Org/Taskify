<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import draggable from 'vuedraggable'
import type { BoardList, Card, CardField, Label } from '~/types/api'

const props = defineProps<{ list: BoardList, lists: BoardList[], background: string | null, labels: Label[], boardKey: string, hidden?: CardField[], readonly?: boolean, matches?: (card: Card) => boolean }>()
const { canManage, editList, removeList, moveList, addCard, saveCardPosition, startMove, endMove } = useBoard()
const attempt = useErrorToast()
const renaming = ref(false)
const deleting = ref(false)
const configuring = ref(false)
const isOver = computed(() => !!props.list.card_limit && props.list.cards.length > props.list.card_limit)
const adding = ref(false)

const index = computed(() => props.lists.findIndex(item => item.id === props.list.id))

const items = computed<DropdownMenuItem[][]>(() => [
  [
    { label: t('common.rename'), icon: 'i-lucide-pencil', onSelect: () => {
      renaming.value = true
    } },
    { label: t('common.settings'), icon: 'i-lucide-settings-2', onSelect: () => {
      configuring.value = true
    } },
    { label: t('column.moveBack'), icon: 'i-lucide-arrow-left', disabled: index.value === 0, onSelect: () => move(-1) },
    { label: t('column.moveForward'), icon: 'i-lucide-arrow-right', disabled: index.value === props.lists.length - 1, onSelect: () => move(1) }
  ],
  canManage.value
    ? [{ label: t('common.delete'), icon: 'i-lucide-trash-2', color: 'error', onSelect: () => {
        deleting.value = true
      } }]
    : []
])

function move(step: number) {
  return attempt(() => moveList(props.list, index.value + step))
}

function onChange(event: { moved?: { element: Card }, added?: { element: Card } }) {
  const card = (event.moved ?? event.added)?.element
  if (card) attempt(() => saveCardPosition(props.list, card))
}
</script>

<template>
  <section
    class="flex w-full shrink-0 flex-col gap-4 rounded-xl bg-column p-3 md:w-64"
    :aria-label="list.title"
  >
    <div class="flex items-center justify-between gap-2">
      <InlineTitle
        v-if="renaming"
        :label="t('board.columnTitle')"
        :initial="list.title"
        :save="title => editList(list, { title })"
        @close="renaming = false"
      />
      <h2
        v-else
        data-handle
        class="flex-1 truncate font-bold"
        :class="{ 'cursor-grab': !readonly }"
        :title="list.title"
        @dblclick="renaming = !readonly"
      >
        {{ list.title }}
      </h2>
      <UBadge
        v-if="list.card_limit"
        :label="`${list.cards.length}/${list.card_limit}`"
        :color="isOver ? 'error' : 'neutral'"
        variant="subtle"
        size="sm"
        :aria-label="t('column.limitOf', { count: list.cards.length, limit: list.card_limit })"
      />
      <UDropdownMenu
        v-if="!readonly"
        :items="items"
      >
        <UButton
          icon="i-lucide-ellipsis"
          color="neutral"
          variant="link"
          size="sm"
          class="text-inherit"
          :aria-label="t('common.actionsFor', { name: list.title })"
        />
      </UDropdownMenu>
      <BoardColumnForm
        v-model:open="configuring"
        :list="list"
      />
      <DeleteModal
        v-model:open="deleting"
        :title="t('column.delete')"
        :name="list.title"
        :note="t('column.deleteNote')"
        :action="() => removeList(list)"
      />
    </div>

    <!-- eslint-disable-next-line vue/no-mutating-props -- the cards are shared state that draggable reorders in place -->
    <draggable
      :list="list.cards"
      group="cards"
      item-key="id"
      ghost-class="opacity-40"
      :disabled="readonly"
      :delay="150"
      :delay-on-touch-only="true"
      class="-m-1 flex md:max-h-[calc(100dvh-24rem)] md:min-h-24 min-h-4 flex-col gap-2 overflow-y-auto p-1"
      @start="startMove"
      @end="endMove"
      @change="onChange"
    >
      <template #item="{ element }">
        <BoardTask
          :card="element"
          :labels="labels"
          :board-key="boardKey"
          :hidden="hidden"
          :class="{ hidden: matches && !matches(element) }"
        />
      </template>
    </draggable>

    <template v-if="!readonly">
      <InlineTitle
        v-if="adding"
        :label="t('board.cardTitle')"
        :save="title => addCard(list, title)"
        @close="adding = false"
      />
      <UButton
        v-else
        :label="t('board.addCard')"
        icon="i-lucide-plus"
        variant="soft"
        :color="background ? 'neutral' : 'primary'"
        block
        @click="adding = true"
      />
    </template>
  </section>
</template>
