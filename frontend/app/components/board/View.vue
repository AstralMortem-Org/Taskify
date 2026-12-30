<script setup lang="ts">
import draggable from 'vuedraggable'
import type { BoardDetail, BoardList, Card, PublicBoard } from '~/types/api'

const props = defineProps<{ board: PublicBoard | BoardDetail, readonly?: boolean }>()
const { aside, plan, filter, people, addList, saveListPosition, startMove, endMove, loadAside } = useBoard()
const attempt = useErrorToast()
const toast = useToast()
const route = useRoute()
const adding = ref(false)

function onChange(event: { moved?: { element: BoardList } }) {
  const list = event.moved?.element
  if (list) attempt(() => saveListPosition(list))
}

const isMember = computed(() => 'people' in props.board)
const view = computed(() => isMember.value ? String(route.query.view ?? '') : '')
// These show cards that are not on the board as well.
const isPlanning = computed(() => ['backlog', 'timeline'].includes(view.value))
const sprint = computed(() => 'sprints' in props.board ? props.board.sprints.find(sprint => sprint.status === 'active') : undefined)
const views = [
  { label: 'Board', icon: 'i-lucide-square-kanban', view: undefined },
  { label: 'Backlog', icon: 'i-lucide-list-ordered', view: 'backlog' },
  { label: 'Timeline', icon: 'i-lucide-chart-gantt', view: 'timeline' },
  { label: 'Reports', icon: 'i-lucide-chart-line', view: 'reports' }
]

// The address names the open card (?card=42), so that it can be shared.
const opened = computed(() => {
  const number = Number(route.query.card)
  if (!number) return null
  if (isPlanning.value) {
    const planned = withList(plan.value.find(card => card.number === number))
    if (planned) return planned
  }
  for (const list of props.board.lists) {
    const card = list.cards.find(card => card.number === number)
    if (card) return { list, card }
  }
  return aside.value?.number === number ? withList(aside.value) : null
})
function withList(card: Card | undefined) {
  const list = card && props.board.lists.find(list => list.id === card.list_id)
  return list ? { list, card } : null
}

const shown = shallowRef(opened.value) // stays while the dialog fades out
watch(opened, (now) => {
  if (now) shown.value = now
})
const open = computed({
  get: () => !!route.query.card && shown.value?.card.number === Number(route.query.card),
  set: () => closeCard()
})

function closeCard() {
  return navigateTo({ query: { ...route.query, card: undefined } }, { replace: true })
}

watch([() => route.query.card, opened], async ([number, found]) => {
  if (!number || found) return
  if (isMember.value) await loadAside(Number(number)).catch(() => {})
  if (opened.value || route.query.card !== number) return
  toast.add({ title: 'This card does not exist any more', color: 'error' })
  await closeCard()
}, { immediate: true })

const matches = computed(() => isMember.value ? cardMatcher(filter.value, props.board.key, people.value, props.board.labels, 'epics' in props.board ? props.board.epics : []) : undefined)
const cards = computed(() => isPlanning.value ? plan.value : props.board.lists.flatMap(list => list.cards))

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
        <BoardIntegrations v-if="'right' in board && board.right === 'manage'" />
        <BoardArchive />
        <BoardMembers />
      </div>
    </div>
    <div
      v-if="isMember"
      class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-3"
    >
      <nav
        class="-mx-1 flex max-w-full gap-1 overflow-x-auto p-1"
        aria-label="Views of the board"
      >
        <UButton
          v-for="item in views"
          :key="item.label"
          :label="item.label"
          :icon="item.icon"
          color="neutral"
          :variant="route.query.view === item.view ? 'soft' : 'ghost'"
          :aria-current="route.query.view === item.view ? 'page' : undefined"
          :to="{ query: { view: item.view } }"
          :active="false"
        />
      </nav>
      <div
        v-if="sprint && !view"
        class="flex min-w-0 flex-1 flex-wrap items-center justify-end gap-x-3 gap-y-1 text-sm"
      >
        <span class="font-semibold">{{ sprint.name }}</span>
        <span
          v-if="sprint.goal"
          class="truncate"
          :title="sprint.goal"
        >{{ sprint.goal }}</span>
        <span v-if="sprint.end_date">{{ describeDaysLeft(sprint.end_date) }}</span>
        <BoardSprintActions
          v-if="!readonly"
          :sprint="sprint"
        />
      </div>
    </div>
    <BoardFilters
      v-if="isMember && view !== 'reports'"
      :cards="cards"
      :matches="matches!"
      class="mb-4"
    />

    <BoardBacklog
      v-if="view === 'backlog'"
      :matches="matches!"
    />
    <BoardTimeline
      v-else-if="view === 'timeline'"
      :matches="matches!"
    />
    <BoardReports v-else-if="view === 'reports'" />
    <p
      v-else-if="readonly && !board.lists.length"
      class="py-10 text-center"
    >
      This board is empty.
    </p>
    <!-- eslint-disable-next-line vue/no-mutating-props -- the list is shared state that draggable reorders in place -->
    <draggable
      v-if="!view"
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
          :matches="matches"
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
