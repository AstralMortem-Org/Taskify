<script setup lang="ts">
import type { Sprint } from '~/types/api'

const props = defineProps<{ sprint: Sprint }>()
const open = defineModel<boolean>('open', { default: false })
const { board, completeSprint } = useBoard()
const attempt = useErrorToast()
const target = ref('backlog')

const cards = computed(() => board.value?.lists.flatMap(list => list.cards).filter(card => card.sprint_id === props.sprint.id) ?? [])
const left = computed(() => cards.value.filter(card => !card.is_completed).length)
const targets = computed(() => [
  { value: 'backlog', label: 'Backlog' },
  ...board.value?.sprints.filter(sprint => sprint.status === 'planned').map(sprint => ({ value: sprint.id, label: sprint.name })) ?? []
])

async function complete() {
  if (await attempt(() => completeSprint(props.sprint, target.value === 'backlog' ? null : target.value))) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    title="Complete sprint"
    :ui="{ footer: 'justify-end' }"
  >
    <template #body>
      <p>
        <strong class="wrap-anywhere">{{ sprint.name }}</strong>: {{ cards.length - left }} of {{ countOf(cards.length, 'card') }} completed.
        They leave the board, and search still finds them.
      </p>
      <UFormField
        v-if="left"
        :label="`Move ${countOf(left, 'open card')} to`"
        class="mt-4"
      >
        <USelect
          v-model="target"
          :items="targets"
          class="w-full"
        />
      </UFormField>
    </template>
    <template #footer>
      <UButton
        label="Cancel"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        label="Complete"
        loading-auto
        @click="complete"
      />
    </template>
  </UModal>
</template>
