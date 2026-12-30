<script setup lang="ts">
import type { Sprint } from '~/types/api'

// Everything one can do to a sprint, with the dialogs for it.
const props = defineProps<{ sprint: Sprint }>()
const { board, removeSprint } = useBoard()
const editing = ref(false)
const starting = ref(false)
const completing = ref(false)
const deleting = ref(false)

const isActive = computed(() => props.sprint.status === 'active')
const otherActive = computed(() => !isActive.value && !!board.value?.sprints.some(sprint => sprint.status === 'active'))

const items = computed(() => [
  { label: 'Edit', icon: 'i-lucide-pencil', onSelect: () => {
    editing.value = true
  } },
  ...(isActive.value
    ? []
    : [{ label: 'Delete', icon: 'i-lucide-trash-2', color: 'error' as const, onSelect: () => {
        deleting.value = true
      } }])
])
</script>

<template>
  <div class="flex items-center gap-1">
    <UButton
      v-if="isActive"
      label="Complete sprint"
      color="neutral"
      variant="outline"
      size="sm"
      @click="completing = true"
    />
    <UButton
      v-else
      label="Start sprint"
      size="sm"
      variant="soft"
      :disabled="otherActive"
      :title="otherActive ? 'Complete the active sprint first' : undefined"
      @click="starting = true"
    />
    <UDropdownMenu :items="items">
      <UButton
        icon="i-lucide-ellipsis"
        color="neutral"
        variant="ghost"
        size="sm"
        :aria-label="`Actions for ${sprint.name}`"
      />
    </UDropdownMenu>
    <BoardSprintForm
      v-model:open="editing"
      :sprint="sprint"
    />
    <BoardSprintForm
      v-model:open="starting"
      :sprint="sprint"
      start
    />
    <BoardSprintComplete
      v-model:open="completing"
      :sprint="sprint"
    />
    <DeleteModal
      v-model:open="deleting"
      kind="sprint"
      :name="sprint.name"
      note="Its cards go to the backlog."
      :action="() => removeSprint(sprint)"
    />
  </div>
</template>
