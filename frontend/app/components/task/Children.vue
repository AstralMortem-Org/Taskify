<script setup lang="ts">
import type { Card } from '~/types/api'

const props = defineProps<{ card: Card, boardKey: string }>()
const { detail, load } = useCard()
const { canEdit, addPlanned } = useBoard()
const attempt = useErrorToast()
const route = useRoute()
const title = ref('')
const isEpic = computed(() => props.card.type === 'epic')
const done = computed(() => detail.value?.children.filter(card => card.is_completed).length ?? 0)

async function add() {
  const value = title.value.trim()
  if (!value) return
  const added = await attempt(async () => {
    const { id, list_id, in_backlog } = props.card
    await addPlanned(value, { type: isEpic.value ? 'task' : 'subtask', parent_id: id, in_backlog }, list_id)
    await load(props.card)
  })
  if (added) title.value = ''
}
</script>

<template>
  <section
    v-if="detail && (detail.children.length || (canEdit && !card.is_archived))"
    class="flex flex-col gap-2"
    :aria-label="isEpic ? t('children.epic') : t('children.subtasks')"
  >
    <h3 class="flex items-center justify-between font-semibold">
      {{ isEpic ? t('children.epic') : t('children.subtasks') }}
      <span
        v-if="detail.children.length"
        class="text-sm font-normal text-muted"
      >{{ t('common.doneOf', { done, total: detail.children.length }) }}</span>
    </h3>
    <UProgress
      v-if="detail.children.length"
      :model-value="done"
      :max="detail.children.length"
      size="sm"
      :aria-label="t('common.progress')"
    />
    <ul class="flex flex-col gap-1">
      <li
        v-for="child in detail.children"
        :key="child.id"
      >
        <TaskBrief
          :card="child"
          :board-key="boardKey"
          :to="{ query: { ...route.query, card: child.number } }"
        />
      </li>
    </ul>
    <form
      v-if="canEdit && !card.is_archived"
      class="flex gap-2"
      @submit.prevent="add"
    >
      <UInput
        v-model="title"
        :placeholder="isEpic ? t('children.addCard') : t('children.addSubtask')"
        :aria-label="isEpic ? t('children.newCard') : t('children.newSubtask')"
        maxlength="255"
        class="flex-1"
      />
      <UButton
        type="submit"
        :label="t('common.add')"
        color="neutral"
        variant="outline"
        :disabled="!title.trim()"
      />
    </form>
  </section>
</template>
