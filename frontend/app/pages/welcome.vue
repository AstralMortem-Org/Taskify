<script setup lang="ts">
import type { BoardList } from '~/types/api'

definePageMeta({ layout: 'auth', middleware: 'auth' })
useSeoMeta({ title: t('welcome.title') })

const { create } = useBoards()
const api = useApi()
const attempt = useErrorToast()

const step = ref(0)
const state = reactive({ board: '', lists: ['', '', ''], cards: ['', '', ''] })
const saving = ref(false)

const steps = [
  { title: t('welcome.board') },
  { title: t('welcome.columns') },
  { title: t('search.cards') }
]
const filled = (titles: string[]) => titles.map(title => title.trim()).filter(Boolean)
const isLast = computed(() => step.value === 2 || (step.value === 1 && !filled(state.lists).length))

// Everything is created at the end, so going back or leaving half-way makes no mess.
async function finish() {
  saving.value = true
  let path = ''
  await attempt(async () => {
    const board = await create({ title: state.board, description: null, background: null, workspace_id: null, is_shared: true })
    path = `/boards/${board.id}`
    let first: BoardList | undefined
    for (const title of filled(state.lists)) {
      const list = await api<BoardList>(`/boards/${board.id}/lists`, { method: 'POST', body: { title } })
      first ??= list
    }
    if (!first) return
    for (const title of filled(state.cards)) {
      await api(`/lists/${first.id}/cards`, { method: 'POST', body: { title } })
    }
  })
  saving.value = false
  // Once the board exists the rest can be added there, even if a step failed.
  if (path) await navigateTo(path)
}

function next() {
  if (isLast.value) return finish()
  step.value++
}
</script>

<template>
  <UForm
    :state="state"
    class="flex flex-col gap-6"
    @submit="next"
  >
    <h1 class="text-center text-xl font-semibold">
      {{ t('welcome.heading') }}
    </h1>
    <UStepper
      :model-value="step"
      :items="steps"
      size="sm"
      disabled
    />
    <UFormField
      v-if="step === 0"
      key="board"
      :label="t('welcome.boardName')"
      required
    >
      <UInput
        v-model="state.board"
        :placeholder="t('welcome.myBoard')"
        maxlength="255"
        required
        autofocus
        class="w-full"
      />
    </UFormField>
    <fieldset
      v-else-if="step === 1"
      key="lists"
      class="flex flex-col gap-3"
    >
      <legend class="mb-1 text-sm font-medium">
        {{ t('welcome.nameColumns') }}
      </legend>
      <UInput
        v-for="(example, i) in [t('welcome.toDo'), t('welcome.inProgress'), t('welcome.done')]"
        :key="example"
        v-model="state.lists[i]"
        :placeholder="example"
        :aria-label="t('welcome.column', { number: i + 1 })"
        maxlength="255"
      />
    </fieldset>
    <fieldset
      v-else
      key="cards"
      class="flex flex-col gap-3"
    >
      <legend class="mb-1 text-sm font-medium">
        {{ t('welcome.addTo', { name: filled(state.lists)[0] ?? '' }) }}
      </legend>
      <UInput
        v-for="(_, i) in state.cards"
        :key="i"
        v-model="state.cards[i]"
        :placeholder="t('welcome.task', { number: i + 1 })"
        :aria-label="t('welcome.card', { number: i + 1 })"
        maxlength="255"
      />
    </fieldset>
    <div class="flex flex-col gap-2">
      <UButton
        type="submit"
        :label="isLast ? t('welcome.createBoard') : t('auth.continue')"
        :loading="saving"
        block
      />
      <UButton
        v-if="step"
        :label="t('common.back')"
        variant="ghost"
        block
        :disabled="saving"
        @click="step--"
      />
      <UButton
        v-else
        :label="t('welcome.skip')"
        variant="ghost"
        block
        to="/"
      />
    </div>
  </UForm>
</template>
