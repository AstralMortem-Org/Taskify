<script setup lang="ts">
import draggable from 'vuedraggable'
import type { Card, Place, Sprint } from '~/types/api'

interface Section extends Place {
  key: string
  title: string
  sprint?: Sprint
  cards: Card[]
}

interface ChangeEvent {
  moved?: { element: Card, newIndex: number }
  added?: { element: Card, newIndex: number }
}

defineProps<{ matches: (card: Card) => boolean }>()
const { board, plan, people, canEdit, loadPlan, addPlanned, planCard, addSprint, startMove, endMove } = useBoard()
const attempt = useErrorToast()
const route = useRoute()
const adding = ref('')
const loaded = ref(false)

// Whatever changes the board may change its plan as well.
watch(board, async () => {
  if (board.value && await attempt(loadPlan)) loaded.value = true
}, { immediate: true })
onUnmounted(() => {
  plan.value = []
})

const sections = ref<Section[]>([])
watch([plan, () => board.value?.sprints], () => {
  const inPlace = (sprintId: string | null, inBacklog: boolean) =>
    plan.value.filter(card => card.sprint_id === sprintId && card.in_backlog === inBacklog)
  const sprints = [...board.value?.sprints ?? []].sort((a, b) => Number(b.status === 'active') - Number(a.status === 'active'))
  const loose = inPlace(null, false)
  sections.value = [
    ...sprints.map(sprint => ({ key: sprint.id, title: sprint.name, sprint, sprint_id: sprint.id, in_backlog: false, cards: inPlace(sprint.id, false) })),
    ...(loose.length ? [{ key: 'board', title: 'On the board without a sprint', sprint_id: null, in_backlog: false, cards: loose }] : []),
    { key: 'backlog', title: 'Backlog', sprint_id: null, in_backlog: true, cards: inPlace(null, true) }
  ]
}, { immediate: true })

function send(card: Card, { sprint_id, in_backlog }: Place, position?: number) {
  return attempt(() => planCard(card, { sprint_id, in_backlog }, position))
}

function onChange(section: Section, event: ChangeEvent) {
  const change = event.moved ?? event.added
  if (change) send(change.element, section, change.newIndex)
}

function actions(section: Section, card: Card, index: number) {
  return [
    [
      { label: 'Move up', icon: 'i-lucide-arrow-up', disabled: index === 0, onSelect: () => { send(card, section, index - 1) } },
      { label: 'Move down', icon: 'i-lucide-arrow-down', disabled: index === section.cards.length - 1, onSelect: () => { send(card, section, index + 1) } }
    ],
    sections.value.filter(other => other.key !== section.key).map(other => ({
      label: `To ${other.title}`, icon: 'i-lucide-corner-up-right', onSelect: () => { send(card, other) }
    }))
  ]
}

function typeOf(card: Card) {
  return cardTypes[card.type]
}

function epicOf(card: Card) {
  return board.value?.epics.find(epic => epic.id === card.parent_id)
}

function assigneeOf(card: Card) {
  return people.value.find(person => person.id === card.assigned_to_id)
}

function summary({ sprint, cards }: Section) {
  const points = sumEstimates(cards)
  const parts = [countOf(cards.length, 'card')]
  if (sprint?.status === 'active' && points) parts.push(`${sumEstimates(cards.filter(card => card.is_completed))} of ${countOf(points, 'point')} done`)
  else if (points) parts.push(countOf(points, 'point'))
  if (sprint?.start_date && sprint.end_date) parts.unshift(`${formatDay(sprint.start_date)} – ${formatDay(sprint.end_date)}`)
  return parts.join(' · ')
}
</script>

<template>
  <USkeleton
    v-if="!loaded"
    class="h-64"
  />
  <div
    v-else
    class="flex flex-col gap-4"
  >
    <section
      v-for="section in sections"
      :key="section.key"
      class="rounded-2xl bg-column p-4 text-default"
      :aria-label="section.title"
    >
      <header class="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 class="font-bold wrap-anywhere">
          {{ section.title }}
        </h2>
        <UBadge
          v-if="section.sprint?.status === 'active'"
          label="Active"
          size="sm"
          variant="subtle"
        />
        <span class="text-sm">{{ summary(section) }}</span>
        <BoardSprintActions
          v-if="section.sprint && canEdit"
          :sprint="section.sprint"
          class="ml-auto"
        />
        <UButton
          v-else-if="section.in_backlog && canEdit"
          label="Create sprint"
          color="neutral"
          variant="outline"
          size="sm"
          class="ml-auto"
          loading-auto
          @click="() => attempt(() => addSprint(`Sprint ${(board?.sprints.length ?? 0) + 1}`))"
        />
        <p
          v-if="section.sprint?.goal"
          class="w-full text-sm wrap-anywhere"
        >
          {{ section.sprint.goal }}
        </p>
      </header>

      <draggable
        :list="section.cards"
        group="plan"
        item-key="id"
        ghost-class="opacity-40"
        :disabled="!canEdit"
        :delay="150"
        :delay-on-touch-only="true"
        class="flex min-h-10 flex-col gap-1"
        @start="startMove"
        @end="endMove"
        @change="(event: ChangeEvent) => onChange(section, event)"
      >
        <template #item="{ element, index }">
          <div
            class="flex items-center gap-2 rounded-lg bg-default px-2 py-1.5 text-sm"
            :class="{ hidden: !matches(element) }"
          >
            <UIcon
              :name="typeOf(element).icon"
              class="shrink-0"
              :class="typeOf(element).color"
              :aria-label="typeOf(element).label"
            />
            <NuxtLink
              :to="{ query: { ...route.query, card: element.number } }"
              draggable="false"
              class="flex min-w-0 flex-1 items-baseline gap-2 rounded outline-primary hover:underline focus-visible:outline-2"
            >
              <span class="shrink-0 text-xs text-muted">{{ board?.key }}-{{ element.number }}</span>
              <span
                class="truncate font-medium"
                :class="{ 'text-muted line-through': element.is_completed }"
              >{{ element.title }}</span>
            </NuxtLink>
            <UBadge
              v-if="epicOf(element)"
              :label="epicOf(element)!.title"
              icon="i-lucide-zap"
              color="secondary"
              variant="subtle"
              size="sm"
              class="hidden max-w-32 sm:flex"
            />
            <UBadge
              v-if="element.estimate != null"
              :label="String(element.estimate)"
              color="neutral"
              variant="soft"
              size="sm"
              :aria-label="`Estimate: ${element.estimate}`"
            />
            <UserAvatar
              v-if="assigneeOf(element)"
              :person="assigneeOf(element)!"
              size="3xs"
            />
            <UDropdownMenu
              v-if="canEdit"
              :items="actions(section, element, index)"
            >
              <UButton
                icon="i-lucide-ellipsis"
                color="neutral"
                variant="ghost"
                size="xs"
                :aria-label="`Move ${element.title}`"
              />
            </UDropdownMenu>
          </div>
        </template>
      </draggable>
      <p
        v-if="!section.cards.length"
        class="py-1 text-sm"
      >
        {{ section.sprint ? 'Drag cards here to plan the sprint.' : 'The backlog holds cards that are not on the board yet.' }}
      </p>

      <template v-if="canEdit && section.key !== 'board' && board?.lists.length">
        <InlineTitle
          v-if="adding === section.key"
          label="Card title"
          class="mt-2"
          :save="title => addPlanned(title, { sprint_id: section.sprint_id, in_backlog: section.in_backlog })"
          @close="adding = ''"
        />
        <UButton
          v-else
          label="Add card"
          icon="i-lucide-plus"
          color="neutral"
          variant="link"
          size="sm"
          class="mt-1 px-0 text-inherit"
          @click="adding = section.key"
        />
      </template>
      <p
        v-else-if="canEdit && !board?.lists.length"
        class="text-sm"
      >
        Add a column to the board before you add cards.
      </p>
    </section>
  </div>
</template>
