<script setup lang="ts">
import type { Automation, AutomationFields } from '~/types/api'

const automations = defineModel<Automation[]>({ required: true })
const { board, people } = useBoard()
const api = useApi()
const attempt = useErrorToast()

const triggers: { value: AutomationFields['trigger'], label: string }[] = [
  { value: 'card_created', label: 'a card is added' },
  { value: 'card_moved', label: 'a card is moved to' },
  { value: 'card_completed', label: 'a card is completed' },
  { value: 'pull_request_opened', label: 'its pull request is opened' },
  { value: 'pull_request_merged', label: 'its pull request is merged' }
]
const actions: { value: AutomationFields['action'], label: string }[] = [
  { value: 'move', label: 'move it to' },
  { value: 'assign', label: 'assign it to' },
  { value: 'add_label', label: 'add the label' },
  { value: 'set_priority', label: 'set the priority to' },
  { value: 'complete', label: 'complete it' }
]

const columns = computed(() => board.value?.lists.map(list => ({ value: list.id, label: list.title })) ?? [])
const values = computed<Record<AutomationFields['action'], { value: string, label: string }[]>>(() => ({
  move: columns.value,
  assign: people.value.map(person => ({ value: person.id, label: personName(person) })),
  add_label: board.value?.labels.map(label => ({ value: label.id, label: label.name })) ?? [],
  set_priority: toItems(cardPriorities),
  complete: []
}))

const state = reactive({
  trigger: 'card_moved' as AutomationFields['trigger'],
  trigger_list_id: undefined as string | undefined,
  action: 'assign' as AutomationFields['action'],
  value: undefined as string | undefined
})
watch(() => state.action, () => {
  state.value = undefined
})
const isReady = computed(() => (state.trigger !== 'card_moved' || state.trigger_list_id) && (state.action === 'complete' || state.value))

function labelOf(items: { value: string, label: string }[], value: string | null) {
  return items.find(item => item.value === value)?.label ?? 'something no longer here'
}

function describe(rule: Automation) {
  const when = labelOf(triggers, rule.trigger) + (rule.trigger === 'card_moved' ? ` ${labelOf(columns.value, rule.trigger_list_id)}` : '')
  const then = labelOf(actions, rule.action) + (rule.action === 'complete' ? '' : ` ${labelOf(values.value[rule.action], rule.value)}`)
  return `When ${when}, ${then}`
}

function add() {
  return attempt(async () => {
    automations.value.push(await api<Automation>(`/boards/${board.value!.id}/automations`, {
      method: 'POST',
      body: { ...state, trigger_list_id: state.trigger === 'card_moved' ? state.trigger_list_id : null, value: state.value ?? null }
    }))
    state.value = undefined
  })
}

function remove(rule: Automation) {
  return attempt(async () => {
    await api(`/automations/${rule.id}`, { method: 'DELETE' })
    automations.value = automations.value.filter(item => item.id !== rule.id)
  })
}
</script>

<template>
  <div class="flex flex-col gap-4 pt-2">
    <ul
      v-if="automations.length"
      class="flex flex-col gap-1"
    >
      <li
        v-for="rule in automations"
        :key="rule.id"
        class="flex items-center gap-2"
      >
        <span class="min-w-0 flex-1 wrap-anywhere">{{ describe(rule) }}</span>
        <UButton
          icon="i-lucide-trash-2"
          color="error"
          variant="ghost"
          loading-auto
          :aria-label="`Delete the rule: ${describe(rule)}`"
          @click="() => remove(rule)"
        />
      </li>
    </ul>
    <p
      v-else
      class="text-sm text-muted"
    >
      No rules yet. Rules run from top to bottom, and what a rule does starts no other rule.
    </p>
    <form
      class="flex flex-col gap-3 border-t border-default pt-4"
      @submit.prevent="add"
    >
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-12">When</span>
        <USelect
          v-model="state.trigger"
          :items="triggers"
          aria-label="When"
          class="min-w-56 flex-1"
        />
        <USelect
          v-if="state.trigger === 'card_moved'"
          v-model="state.trigger_list_id"
          :items="columns"
          placeholder="Choose a column"
          aria-label="Column it is moved to"
          class="min-w-40 flex-1"
        />
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-12">then</span>
        <USelect
          v-model="state.action"
          :items="actions"
          aria-label="Then"
          class="min-w-56 flex-1"
        />
        <USelect
          v-if="state.action !== 'complete'"
          v-model="state.value"
          :items="values[state.action]"
          placeholder="Choose"
          aria-label="To what"
          class="min-w-40 flex-1"
        />
      </div>
      <UButton
        type="submit"
        label="Add rule"
        class="self-end"
        :disabled="!isReady"
      />
    </form>
  </div>
</template>
