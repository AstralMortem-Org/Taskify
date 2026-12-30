<script setup lang="ts">
import type { Card, Label } from '~/types/api'

const props = defineProps<{ card: Card, labels: Label[], boardKey: string }>()
const { board, people } = useBoard()
const route = useRoute()

function open() {
  return navigateTo({ query: { ...route.query, card: props.card.number } })
}

// The root is not a <button>, as Firefox does not let those be dragged, and must stay the only
// root node (not even a comment beside it), or vuedraggable cannot find the card behind it.
// Its Enter key is prevented, or it would go on to press the dialog's Close button.

const assignee = computed(() => people.value.find(person => person.id === props.card.assigned_to_id))
const shownLabels = computed(() => props.labels.filter(label => props.card.label_ids.includes(label.id)))
const epic = computed(() => props.card.parent_id ? board.value?.epics.find(epic => epic.id === props.card.parent_id) : undefined)
const counts = computed(() => props.card.counts)
const due = computed(() => props.card.due_date ? new Date(props.card.due_date) : null)
const overdue = computed(() => !!due.value && !props.card.is_completed && due.value.getTime() < Date.now())
</script>

<template>
  <div
    role="button"
    tabindex="0"
    class="flex cursor-pointer flex-col gap-1 rounded-[10px] bg-default p-2 text-sm text-default outline-primary hover:ring hover:ring-accented focus-visible:outline-2"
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
        aria-label="Completed"
      />
      <span
        class="wrap-anywhere"
        :class="{ 'text-muted line-through': card.is_completed }"
      >{{ card.title }}</span>
    </span>
    <span
      v-if="due || counts?.comments || counts?.attachments || counts?.checklist_total || counts?.subtasks_total || counts?.blocked_by"
      class="flex flex-wrap items-center gap-x-2 text-xs text-muted"
    >
      <span
        v-if="due"
        class="flex items-center gap-1"
        :class="{ 'text-error': overdue }"
      >
        <UIcon name="i-lucide-clock" />
        {{ due.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) }}
        <span
          v-if="overdue"
          class="sr-only"
        >(overdue)</span>
      </span>
      <span
        v-if="counts?.blocked_by && !card.is_completed"
        class="flex items-center gap-1 text-error"
        :title="`Blocked by ${countOf(counts.blocked_by, 'card')}`"
      >
        <UIcon name="i-lucide-octagon-minus" /> Blocked
      </span>
      <span
        v-if="counts?.subtasks_total"
        class="flex items-center gap-1"
        :aria-label="`${counts.subtasks_done} of ${countOf(counts.subtasks_total, 'card')} inside done`"
      >
        <UIcon name="i-lucide-network" /> {{ counts.subtasks_done }}/{{ counts.subtasks_total }}
      </span>
      <span
        v-if="counts?.checklist_total"
        class="flex items-center gap-1"
        :aria-label="`${counts.checklist_done} of ${counts.checklist_total} checklist items done`"
      >
        <UIcon name="i-lucide-list-checks" /> {{ counts.checklist_done }}/{{ counts.checklist_total }}
      </span>
      <span
        v-if="counts?.comments"
        class="flex items-center gap-1"
        :aria-label="`Comments: ${counts.comments}`"
      >
        <UIcon name="i-lucide-message-square" /> {{ counts.comments }}
      </span>
      <span
        v-if="counts?.attachments"
        class="flex items-center gap-1"
        :aria-label="`Files: ${counts.attachments}`"
      >
        <UIcon name="i-lucide-paperclip" /> {{ counts.attachments }}
      </span>
    </span>
    <span class="flex min-h-5 items-center gap-1.5 text-xs text-muted">
      <UIcon
        :name="cardTypes[card.type].icon"
        :class="cardTypes[card.type].color"
        :aria-label="cardTypes[card.type].label"
      />
      {{ boardKey }}-{{ card.number }}
      <UIcon
        :name="cardPriorities[card.priority].icon"
        :class="cardPriorities[card.priority].color"
        :aria-label="`Priority: ${cardPriorities[card.priority].label}`"
      />
      <span class="ml-auto flex items-center gap-1.5">
        <UBadge
          v-if="card.estimate != null"
          :label="String(card.estimate)"
          color="neutral"
          variant="soft"
          size="sm"
          :aria-label="`Estimate: ${card.estimate}`"
        />
        <UserAvatar
          v-if="assignee"
          :person="assignee"
          size="3xs"
        />
      </span>
    </span>
  </div>
</template>
