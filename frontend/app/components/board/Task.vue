<script setup lang="ts">
import type { BoardList, Card } from '~/types/api'

const props = defineProps<{ card: Card, list: BoardList, lists: BoardList[], readonly?: boolean }>()
const { board } = useBoard()
const open = ref(false)

// The root is not a <button>, as Firefox does not let those be dragged, and must stay the only
// root node (not even a comment beside it), or vuedraggable cannot find the card behind it.
// Its Enter key is prevented, or it would go on to press the dialog's Close button.

const assignee = computed(() => {
  const id = props.card.assigned_to_id
  return id && board.value ? [board.value.owner, ...board.value.members].find(person => person.id === id) : undefined
})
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
      v-if="due || assignee"
      class="flex min-h-5 items-center justify-between gap-2 text-xs text-muted"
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
      :readonly="readonly"
    />
  </div>
</template>
