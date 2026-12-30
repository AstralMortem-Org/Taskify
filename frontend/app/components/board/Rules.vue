<script setup lang="ts">
import type { Automation, AutomationFields } from '~/types/api'

const automations = defineModel<Automation[]>({ required: true })
const { board, people } = useBoard()
const api = useApi()
const attempt = useErrorToast()

const triggers: { value: AutomationFields['trigger'], label: string }[] = [
  { value: 'card_created', label: t('rules.card_created') },
  { value: 'card_moved', label: t('rules.card_moved') },
  { value: 'card_completed', label: t('rules.card_completed') },
  { value: 'pull_request_opened', label: t('rules.pull_request_opened') },
  { value: 'pull_request_merged', label: t('rules.pull_request_merged') }
]
const actions: { value: AutomationFields['action'], label: string }[] = [
  { value: 'move', label: t('rules.move') },
  { value: 'assign', label: t('rules.assign') },
  { value: 'add_label', label: t('rules.add_label') },
  { value: 'set_priority', label: t('rules.set_priority') },
  { value: 'complete', label: t('rules.complete') }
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
// Starting points. What only the board knows, such as the column, is left to choose.
const recipes: { icon: string, title: string, trigger: AutomationFields['trigger'], action: AutomationFields['action'] }[] = [
  { icon: 'i-lucide-git-pull-request', title: t('rules.recipeReview'), trigger: 'pull_request_opened', action: 'move' },
  { icon: 'i-lucide-git-merge', title: t('rules.recipeMerged'), trigger: 'pull_request_merged', action: 'complete' },
  { icon: 'i-lucide-user-plus', title: t('rules.recipeAssign'), trigger: 'card_moved', action: 'assign' },
  { icon: 'i-lucide-circle-check', title: t('rules.recipeDone'), trigger: 'card_completed', action: 'move' }
]
const form = useTemplateRef('form')

function start({ trigger, action }: typeof recipes[number]) {
  Object.assign(state, { trigger, action, trigger_list_id: undefined, value: undefined })
  form.value?.focus()
}

const isReady = computed(() => (state.trigger !== 'card_moved' || state.trigger_list_id) && (state.action === 'complete' || state.value))

function labelOf(items: { value: string, label: string }[], value: string | null) {
  return items.find(item => item.value === value)?.label ?? t('rules.gone')
}

function describe(rule: Automation) {
  const when = labelOf(triggers, rule.trigger) + (rule.trigger === 'card_moved' ? ` ${labelOf(columns.value, rule.trigger_list_id)}` : '')
  const then = labelOf(actions, rule.action) + (rule.action === 'complete' ? '' : ` ${labelOf(values.value[rule.action], rule.value)}`)
  return t('rules.sentence', { when, then })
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
  <div class="flex flex-col gap-4">
    <ul
      v-if="automations.length"
      class="flex flex-col gap-2"
    >
      <li
        v-for="rule in automations"
        :key="rule.id"
        class="flex items-center gap-3 rounded-lg p-2 ring ring-default"
      >
        <UIcon
          name="i-lucide-workflow"
          class="size-5 shrink-0 text-secondary"
        />
        <span class="min-w-0 flex-1 wrap-anywhere">{{ describe(rule) }}</span>
        <UButton
          icon="i-lucide-trash-2"
          color="error"
          variant="ghost"
          loading-auto
          :aria-label="t('rules.delete', { rule: describe(rule) })"
          @click="() => remove(rule)"
        />
      </li>
    </ul>
    <p
      v-else
      class="text-sm text-muted"
    >
      {{ t('rules.empty') }}
    </p>
    <section :aria-label="t('rules.recipes')">
      <h3 class="mb-2 text-sm font-medium text-muted">
        {{ t('rules.recipes') }}
      </h3>
      <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <UButton
          v-for="recipe in recipes"
          :key="recipe.title"
          :label="recipe.title"
          :icon="recipe.icon"
          color="neutral"
          variant="outline"
          class="justify-start text-left"
          :ui="{ leadingIcon: 'text-secondary', label: 'whitespace-normal' }"
          @click="start(recipe)"
        />
      </div>
    </section>
    <form
      ref="form"
      tabindex="-1"
      :aria-label="t('rules.new')"
      class="flex flex-col gap-3 rounded-lg bg-muted p-3 outline-primary focus:outline-2"
      @submit.prevent="add"
    >
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-12">{{ t('rules.when') }}</span>
        <USelect
          v-model="state.trigger"
          :items="triggers"
          :aria-label="t('rules.when')"
          class="min-w-56 flex-1"
        />
        <USelect
          v-if="state.trigger === 'card_moved'"
          v-model="state.trigger_list_id"
          :items="columns"
          :placeholder="t('rules.chooseColumn')"
          :aria-label="t('rules.columnLabel')"
          class="min-w-40 flex-1"
        />
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-12">{{ t('rules.then') }}</span>
        <USelect
          v-model="state.action"
          :items="actions"
          :aria-label="t('rules.thenLabel')"
          class="min-w-56 flex-1"
        />
        <USelect
          v-if="state.action !== 'complete'"
          v-model="state.value"
          :items="values[state.action]"
          :placeholder="t('common.choose')"
          :aria-label="t('rules.valueLabel')"
          class="min-w-40 flex-1"
        />
      </div>
      <UButton
        type="submit"
        :label="t('rules.add')"
        class="self-end"
        :disabled="!isReady"
      />
    </form>
  </div>
</template>
