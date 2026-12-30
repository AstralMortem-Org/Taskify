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
  { label: t('common.edit'), icon: 'i-lucide-pencil', onSelect: () => {
    editing.value = true
  } },
  ...(isActive.value
    ? []
    : [{ label: t('common.delete'), icon: 'i-lucide-trash-2', color: 'error' as const, onSelect: () => {
        deleting.value = true
      } }])
])
</script>

<template>
  <div class="flex items-center gap-1">
    <UButton
      v-if="isActive"
      :label="t('sprint.complete')"
      color="neutral"
      variant="outline"
      size="sm"
      @click="completing = true"
    />
    <UButton
      v-else
      :label="t('sprint.start')"
      size="sm"
      variant="soft"
      :disabled="otherActive"
      :title="otherActive ? t('sprint.completeFirst') : undefined"
      @click="starting = true"
    />
    <UDropdownMenu :items="items">
      <UButton
        icon="i-lucide-ellipsis"
        color="neutral"
        variant="ghost"
        class="text-inherit"
        size="sm"
        :aria-label="t('common.actionsFor', { name: sprint.name })"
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
      :title="t('sprint.delete')"
      :name="sprint.name"
      :note="t('sprint.deleteNote')"
      :action="() => removeSprint(sprint)"
    />
  </div>
</template>
