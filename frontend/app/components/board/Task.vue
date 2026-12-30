<script setup lang="ts">
import type { BoardList, Card, Label } from '~/types/api'

const props = defineProps<{ card: Card, list: BoardList, lists: BoardList[], labels: Label[], boardKey: string, readonly?: boolean }>()
const { people } = useBoard()
const open = ref(false)

// The root is not a <button>, as Firefox does not let those be dragged, and must stay the only
// root node (not even a comment beside it), or vuedraggable cannot find the card behind it.
// Its Enter key is prevented, or it would go on to press the dialog's Close button.

const assignee = computed(() => people.value.find(person => person.id === props.card.assigned_to_id))
const shownLabels = computed(() => props.labels.filter(label => props.card.label_ids.includes(label.id)))
const counts = computed(() => props.card.counts)
const due = computed(() => props.card.due_date ? new Date(props.card.due_date) : null)
const overdue = computed(() => !!due.value && !props.card.is_completed && due.value.getTime() < Date.now())
</script>

<template>
  <div
    role="button"
    tabindex="0"
    class="flex cursor-pointer flex-col gap-1 rounded-[10px] bg-default p-2 text-sm text-default outline-primary hover:ring hover:ring-accented focus-visible:outline-2"
    @click="open = true"
    @keydown.enter.self.prevent="open = true"
    @keydown.space.self.prevent="open = true"
  >
    <span
      v-if="shownLabels.length"
      class="flex flex-wrap gap-1"
    >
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
      v-if="due || counts?.comments || counts?.attachments || counts?.checklist_total"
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
      <UserAvatar
        v-if="assignee"
        :person="assignee"
        size="3xs"
        class="ml-auto"
      />
    </span>
    <BoardTaskModal
      v-model:open="open"
      :card="card"
      :list="list"
      :lists="lists"
      :labels="labels"
      :board-key="boardKey"
      :readonly="readonly"
    />
  </div>
</template>
