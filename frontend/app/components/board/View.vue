<script setup lang="ts">
import draggable from 'vuedraggable'
import type { BoardDetail, BoardList, Card, PublicBoard } from '~/types/api'

const props = defineProps<{ board: PublicBoard | BoardDetail, readonly?: boolean }>()
const { aside, plan, filter, people, canManage, addList, saveListPosition, startMove, endMove, loadAside } = useBoard()
const attempt = useErrorToast()
const toast = useToast()
const route = useRoute()
const adding = ref(false)

function onChange(event: { moved?: { element: BoardList } }) {
  const list = event.moved?.element
  if (list) attempt(() => saveListPosition(list))
}

const isMember = computed(() => 'people' in props.board)
const view = computed(() => {
  const asked = isMember.value ? String(route.query.view ?? '') : ''
  return asked === 'automation' && !canManage.value ? '' : asked
})
// These show cards that are not on the board as well.
const isPlanning = computed(() => ['backlog', 'timeline'].includes(view.value))
const sprint = computed(() => 'sprints' in props.board ? props.board.sprints.find(sprint => sprint.status === 'active') : undefined)
const views = computed(() => [
  { label: t('board.one'), icon: 'i-lucide-square-kanban', view: undefined },
  { label: t('board.backlog'), icon: 'i-lucide-list-ordered', view: 'backlog' },
  { label: t('board.timeline'), icon: 'i-lucide-chart-gantt', view: 'timeline' },
  { label: t('board.reports'), icon: 'i-lucide-chart-line', view: 'reports' },
  ...(canManage.value ? [{ label: t('automation.title'), icon: 'i-lucide-workflow', view: 'automation' }] : [])
].map(({ view: name, ...item }) => ({ ...item, to: { query: { view: name } }, active: view.value === (name ?? '') })))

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
  toast.add({ title: t('board.cardGone'), color: 'error' })
  await closeCard()
}, { immediate: true })

const matches = computed(() => isMember.value ? cardMatcher(filter.value, props.board.key, people.value, props.board.labels, 'epics' in props.board ? props.board.epics : []) : undefined)
const cards = computed(() => isPlanning.value ? plan.value : props.board.lists.flatMap(list => list.cards))
</script>

<template>
  <div>
    <UPageHeader>
      <template #title>
        {{ board.title }}
        <UPopover v-if="board.description">
          <ToolButton
            :label="t('board.about')"
            icon="i-lucide-info"
          />
          <template #content>
            <p class="max-w-sm p-3 text-sm font-normal wrap-anywhere whitespace-pre-wrap">
              {{ board.description }}
            </p>
          </template>
        </UPopover>
      </template>
      <template
        v-if="'people' in board"
        #links
      >
        <UBadge
          v-if="readonly"
          :label="t('board.viewOnly')"
          color="neutral"
          variant="subtle"
        />
        <template v-else>
          <BoardCardLook />
          <BoardLabels />
        </template>
        <BoardArchive />
        <BoardMembers />
      </template>
    </UPageHeader>
    <div
      v-if="isMember"
      class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-default"
    >
      <UNavigationMenu
        :items="views"
        :aria-label="t('board.views')"
        highlight
        class="-mx-2.5 max-w-full overflow-x-auto"
        :ui="{ item: 'shrink-0', linkLeadingIcon: 'hidden sm:block' }"
      />
      <div
        v-if="sprint && !view"
        class="flex min-w-0 grow basis-full flex-wrap items-center pb-2 sm:basis-0 sm:justify-end gap-x-3 gap-y-1 text-sm"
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
      v-if="isMember && !['reports', 'automation'].includes(view)"
      :cards="cards"
      :matches="matches!"
      class="mb-4"
    />

    <LazyBoardTimeline
      v-if="view === 'timeline'"
      :matches="matches!"
    />
    <LazyBoardReports v-else-if="view === 'reports'" />
    <LazyBoardAutomation v-else-if="view === 'automation'" />
    <BoardCanvas
      v-else
      :board="board"
    >
      <LazyBoardBacklog
        v-if="view === 'backlog'"
        :matches="matches!"
      />
      <p
        v-else-if="readonly && !board.lists.length"
        class="rounded-xl bg-column py-10 text-center"
      >
        {{ t('board.empty') }}
      </p>
      <UEmpty
        v-if="!view && !readonly && !board.lists.length"
        variant="naked"
        icon="i-lucide-square-kanban"
        :title="t('board.emptyTitle')"
        :description="t('board.emptyText')"
        class="mb-4 bg-column"
      />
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
            :labels="board.labels"
            :board-key="board.key"
            :hidden="board.hidden_card_fields"
            :readonly="readonly"
            :matches="matches"
          />
        </template>
        <template
          v-if="!readonly"
          #footer
        >
          <div class="w-full shrink-0 md:w-72">
            <div
              v-if="adding"
              class="rounded-xl bg-column p-3"
            >
              <InlineTitle
                :label="t('board.columnTitle')"
                :save="addList"
                @close="adding = false"
              />
            </div>
            <UButton
              v-else
              :label="t('board.addColumn')"
              icon="i-lucide-plus"
              color="neutral"
              variant="soft"
              size="lg"
              block
              class="justify-start bg-column"
              @click="adding = true"
            />
          </div>
        </template>
      </draggable>
    </BoardCanvas>
    <LazyBoardTaskModal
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
  </div>
</template>
