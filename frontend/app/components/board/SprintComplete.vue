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
  { value: 'backlog', label: t('board.backlog') },
  ...board.value?.sprints.filter(sprint => sprint.status === 'planned').map(sprint => ({ value: sprint.id, label: sprint.name })) ?? []
])

async function complete() {
  if (await attempt(() => completeSprint(props.sprint, target.value === 'backlog' ? null : target.value))) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="t('sprint.complete')"
    :ui="{ footer: 'justify-end' }"
  >
    <template #body>
      <i18n-t
        keypath="sprint.summary"
        tag="p"
        scope="global"
      >
        <template #name>
          <strong class="wrap-anywhere">{{ sprint.name }}</strong>
        </template>
        <template #done>
          {{ cards.length - left }}
        </template>
        <template #cards>
          {{ countOf(cards.length, 'card') }}
        </template>
      </i18n-t>
      <UFormField
        v-if="left"
        :label="t('sprint.moveOpen', {}, left)"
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
        :label="t('common.cancel')"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        :label="t('sprint.completeShort')"
        loading-auto
        @click="complete"
      />
    </template>
  </UModal>
</template>
