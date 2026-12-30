<script setup lang="ts">
import type { Card, CardField, Label } from '~/types/api'

const props = defineProps<{ card: Card, labels: Label[], boardKey: string, hidden?: CardField[] }>()
const { board, people } = useBoard()
const route = useRoute()

function open() {
  return navigateTo({ query: { ...route.query, card: props.card.number } })
}

// The root is not a <button>, as Firefox does not let those be dragged, and must stay the only
// root node (not even a comment beside it), or vuedraggable cannot find the card behind it.
// Its Enter key is prevented, or it would go on to press the dialog's Close button.

function shows(field: CardField) {
  return !props.hidden?.includes(field)
}

const assignee = computed(() => shows('assignee') && people.value.find(person => person.id === props.card.assigned_to_id))
const shownLabels = computed(() => !shows('labels') ? [] : props.labels.filter(label => props.card.label_ids.includes(label.id)))
const epic = computed(() => shows('epic') && props.card.parent_id ? board.value?.epics.find(epic => epic.id === props.card.parent_id) : undefined)
const counts = computed(() => {
  const { counts } = props.card
  return {
    blocked: props.card.is_completed ? 0 : counts?.blocked_by,
    subtasks: shows('progress') && counts?.subtasks_total ? `${counts.subtasks_done}/${counts.subtasks_total}` : '',
    checklist: shows('progress') && counts?.checklist_total ? `${counts.checklist_done}/${counts.checklist_total}` : '',
    comments: shows('comments') && counts?.comments,
    attachments: shows('attachments') && counts?.attachments
  }
})
const due = computed(() => shows('due_date') && props.card.due_date ? new Date(props.card.due_date) : null)
const overdue = computed(() => !!due.value && !props.card.is_completed && due.value.getTime() < Date.now())
</script>

<template>
  <div
    role="button"
    tabindex="0"
    class="flex cursor-pointer flex-col gap-1.5 rounded-lg bg-default p-3 text-sm text-default shadow-xs ring ring-default outline-primary hover:shadow-sm hover:ring-accented focus-visible:outline-2"
    @click="open"
    @keydown.enter.self.prevent="open"
    @keydown.space.self.prevent="open"
  >
    <span
      v-if="shownLabels.length || epic"
      class="flex flex-wrap gap-1"
    >
      <UBadge
        v-if="epic"
        :label="epic.title"
        icon="i-lucide-zap"
        color="secondary"
        variant="subtle"
        size="sm"
        class="max-w-full"
      />
      <TaskLabel
        v-for="label in shownLabels"
        :key="label.id"
        :label="label"
      />
    </span>
    <span class="flex items-start gap-1.5 font-medium">
      <UIcon
        v-if="card.is_completed"
        name="i-lucide-circle-check"
        class="mt-0.5 shrink-0 text-success"
        :aria-label="t('card.completed')"
      />
      <span
        class="wrap-anywhere"
        :class="{ 'text-muted line-through': card.is_completed }"
      >{{ card.title }}</span>
    </span>
    <span
      v-if="due || Object.values(counts).some(Boolean)"
      class="flex flex-wrap items-center gap-x-2 text-xs text-muted"
    >
      <span
        v-if="due"
        class="flex items-center gap-1"
        :class="{ 'text-error': overdue }"
      >
        <UIcon name="i-lucide-clock" />
        {{ formatMoment(card.due_date!) }}
        <span
          v-if="overdue"
          class="sr-only"
        >{{ t('card.overdue') }}</span>
      </span>
      <span
        v-if="counts.blocked"
        class="flex items-center gap-1 text-error"
        :title="t('card.blockedBy', {}, counts.blocked)"
      >
        <UIcon name="i-lucide-octagon-minus" /> {{ t('card.blocked') }}
      </span>
      <span
        v-if="counts.subtasks"
        class="flex items-center gap-1"
        :aria-label="t('card.insideDone', { done: card.counts!.subtasks_done, total: card.counts!.subtasks_total })"
      >
        <UIcon name="i-lucide-network" /> {{ counts.subtasks }}
      </span>
      <span
        v-if="counts.checklist"
        class="flex items-center gap-1"
        :aria-label="t('card.checklistDone', { done: card.counts!.checklist_done, total: card.counts!.checklist_total })"
      >
        <UIcon name="i-lucide-list-checks" /> {{ counts.checklist }}
      </span>
      <span
        v-if="counts.comments"
        class="flex items-center gap-1"
        :aria-label="t('card.commentsOf', { count: counts.comments })"
      >
        <UIcon name="i-lucide-message-square" /> {{ counts.comments }}
      </span>
      <span
        v-if="counts.attachments"
        class="flex items-center gap-1"
        :aria-label="t('card.filesOf', { count: counts.attachments })"
      >
        <UIcon name="i-lucide-paperclip" /> {{ counts.attachments }}
      </span>
    </span>
    <span
      v-if="shows('type') || shows('key') || shows('priority') || (shows('estimate') && card.estimate != null) || assignee"
      class="flex min-h-5 items-center gap-1.5 text-xs text-muted"
    >
      <UIcon
        v-if="shows('type')"
        :name="cardTypes[card.type].icon"
        :class="cardTypes[card.type].color"
        :aria-label="cardTypes[card.type].label"
      />
      <template v-if="shows('key')">
        {{ boardKey }}-{{ card.number }}
      </template>
      <UIcon
        v-if="shows('priority')"
        :name="cardPriorities[card.priority].icon"
        :class="cardPriorities[card.priority].color"
        :aria-label="t('card.priorityOf', { name: cardPriorities[card.priority].label })"
      />
      <span class="ml-auto flex items-center gap-1.5">
        <UBadge
          v-if="shows('estimate') && card.estimate != null"
          :label="String(card.estimate)"
          color="neutral"
          variant="soft"
          size="sm"
          :aria-label="t('card.estimateOf', { value: card.estimate })"
        />
        <UserAvatar
          v-if="assignee"
          :person="assignee"
          size="2xs"
        />
      </span>
    </span>
  </div>
</template>
