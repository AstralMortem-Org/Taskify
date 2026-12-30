<script setup lang="ts">
import draggable from 'vuedraggable'
import type { BoardDetail, BoardList, PublicBoard } from '~/types/api'

const props = defineProps<{ board: PublicBoard | BoardDetail, readonly?: boolean }>()
const { addList, saveListPosition, startMove, endMove } = useBoard()
const attempt = useErrorToast()
const toast = useToast()
const route = useRoute()
const adding = ref(false)

function onChange(event: { moved?: { element: BoardList } }) {
  const list = event.moved?.element
  if (list) attempt(() => saveListPosition(list))
}

// The address names the open card (?card=42), so that it can be shared.
const opened = computed(() => {
  const number = Number(route.query.card)
  for (const list of number ? props.board.lists : []) {
    const card = list.cards.find(card => card.number === number)
    if (card) return { list, card }
  }
  return null
})
const shown = shallowRef(opened.value) // stays while the dialog fades out
watch(opened, (now) => {
  if (now) shown.value = now
})
const open = computed({
  get: () => !!opened.value,
  set: () => closeCard()
})

function closeCard() {
  return navigateTo({ query: { ...route.query, card: undefined } }, { replace: true })
}

watch(() => route.query.card, async (card) => {
  if (!card || opened.value) return
  toast.add({ title: 'This card does not exist any more', color: 'error' })
  await closeCard()
}, { immediate: true })

const columnStyle = computed(() => tint(props.board.background, 0.8))
</script>

<template>
  <UCard
    class="rounded-4xl"
    :style="tint(board.background, 0.6)"
  >
    <div class="mb-6 flex items-center justify-between gap-4 border-b border-default py-4">
      <div class="flex min-w-0 items-center gap-1">
        <h1 class="truncate text-2xl font-bold">
          {{ board.title }}
        </h1>
        <UPopover v-if="board.description">
          <UButton
            icon="i-lucide-info"
            color="neutral"
            variant="link"
            size="sm"
            class="text-inherit"
            aria-label="Board description"
          />
          <template #content>
            <p class="max-w-sm p-3 text-sm wrap-anywhere whitespace-pre-wrap">
              {{ board.description }}
            </p>
          </template>
        </UPopover>
      </div>
      <div
        v-if="'people' in board"
        class="flex shrink-0 items-center gap-2"
      >
        <UBadge
          v-if="readonly"
          label="View only"
          color="neutral"
          variant="subtle"
        />
        <BoardLabels v-else />
        <BoardMembers />
      </div>
    </div>

    <p
      v-if="readonly && !board.lists.length"
      class="py-10 text-center"
    >
      This board is empty.
    </p>
    <!-- eslint-disable-next-line vue/no-mutating-props -- the list is shared state that draggable reorders in place -->
    <draggable
      :list="board.lists"
      group="lists"
      item-key="id"
      handle="[data-handle]"
      ghost-class="opacity-40"
      :disabled="readonly"
      :delay="150"
      :delay-on-touch-only="true"
      class="flex flex-col gap-4 overflow-x-auto pb-4 md:flex-row md:items-start"
      @start="startMove"
      @end="endMove"
      @change="onChange"
    >
      <template #item="{ element }">
        <BoardColumn
          :list="element"
          :lists="board.lists"
          :background="board.background"
          :labels="board.labels"
          :board-key="board.key"
          :readonly="readonly"
          :style="columnStyle"
        />
      </template>
      <template
        v-if="!readonly"
        #footer
      >
        <div class="w-full shrink-0 md:w-56">
          <div
            v-if="adding"
            class="rounded-2xl bg-column p-4"
            :style="columnStyle"
          >
            <InlineTitle
              label="Column title"
              :save="addList"
              @close="adding = false"
            />
          </div>
          <button
            v-else
            type="button"
            class="w-full cursor-pointer rounded-2xl border-2 border-dashed border-current p-4 text-left font-bold opacity-70 outline-primary hover:opacity-100 focus-visible:outline-2"
            @click="adding = true"
          >
            + Add column
          </button>
        </div>
      </template>
    </draggable>
    <BoardTaskModal
      v-if="shown"
      :key="shown.card.id"
      v-model:open="open"
      :card="shown.card"
      :list="shown.list"
      :lists="board.lists"
      :labels="board.labels"
      :board-key="board.key"
      :readonly="readonly"
    />
  </UCard>
</template>
