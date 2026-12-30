<script setup lang="ts">
import type { Card, CardField } from '~/types/api'

const { board, setCardLook } = useBoard()
const { user } = useAuth()
const attempt = useErrorToast()
const open = ref(false)

const fields: CardField[] = ['labels', 'epic', 'due_date', 'progress', 'comments', 'attachments', 'type', 'key', 'priority', 'estimate', 'assignee']
const hidden = ref<CardField[]>([])
watch(open, () => {
  hidden.value = [...board.value?.hidden_card_fields ?? []]
})

const label = { id: 'sample', name: t('look.sampleLabel'), color: '#7e22ce' }
const sample = computed<Card>(() => ({
  id: 'sample', number: 42, title: t('look.sampleTitle'), description: '', type: 'task', priority: 'high',
  label_ids: [label.id], due_date: `${addDays(toDay(new Date()), 7)}T12:00`, is_completed: false,
  parent_id: board.value?.epics[0]?.id, assigned_to_id: user.value?.id, estimate: 5,
  counts: { comments: 3, attachments: 1, checklist_total: 4, checklist_done: 2, subtasks_total: 0, subtasks_done: 0, blocked_by: 0 }
}))

function toggle(field: CardField, isShown: boolean) {
  hidden.value = isShown ? hidden.value.filter(item => item !== field) : [...hidden.value, field]
}

async function save() {
  if (await attempt(() => setCardLook(hidden.value))) open.value = false
}
</script>

<template>
  <UModal
    v-if="board"
    v-model:open="open"
    :title="t('look.title')"
    :description="t('look.description')"
    :ui="{ footer: 'justify-end' }"
  >
    <ToolButton
      :label="t('look.title')"
      icon="i-lucide-palette"
    />
    <template #body>
      <div class="grid gap-6 sm:grid-cols-2">
        <div class="flex flex-col gap-3">
          <USwitch
            v-for="field in fields"
            :key="field"
            :model-value="!hidden.includes(field)"
            :label="t(`look.${field}`)"
            @update:model-value="value => toggle(field, value)"
          />
        </div>
        <div class="flex flex-col gap-2">
          <h3 class="font-semibold">
            {{ t('look.preview') }}
          </h3>
          <div
            class="rounded-xl bg-column p-4"
            :style="tint(board.background, 0.8)"
            inert
          >
            <BoardTask
              :card="sample"
              :labels="[label]"
              :board-key="board.key"
              :hidden="hidden"
            />
          </div>
        </div>
      </div>
    </template>
    <template #footer>
      <UButton
        v-if="hidden.length"
        :label="t('look.reset')"
        color="neutral"
        variant="ghost"
        class="mr-auto"
        @click="hidden = []"
      />
      <UButton
        :label="t('common.cancel')"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        :label="t('common.save')"
        loading-auto
        @click="save"
      />
    </template>
  </UModal>
</template>
