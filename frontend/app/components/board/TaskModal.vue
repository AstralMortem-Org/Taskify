<script setup lang="ts">
import type { BoardList, Card } from '~/types/api'

const props = defineProps<{ card: Card, list: BoardList, lists: BoardList[], readonly?: boolean }>()
const open = defineModel<boolean>('open', { default: false })
const { board, isOwner, editCard, moveCard, removeCard } = useBoard()
const attempt = useErrorToast()

const state = reactive({
  title: '',
  description: '',
  is_completed: false,
  due_date: '',
  assigned_to_id: undefined as string | undefined,
  list_id: ''
})
watch(open, () => Object.assign(state, {
  title: props.card.title,
  description: props.card.description,
  is_completed: props.card.is_completed,
  due_date: props.card.due_date?.slice(0, 16) ?? '', // what datetime-local accepts
  assigned_to_id: props.card.assigned_to_id ?? undefined,
  list_id: props.list.id
}), { immediate: true })

const columns = computed(() => props.lists.map(list => ({ label: list.title, value: list.id })))
const people = computed(() => {
  const items = board.value
    ? [board.value.owner, ...board.value.members].map(person => ({
        value: person.id,
        label: personName(person),
        avatar: { src: avatarSrc(person), alt: personName(person) }
      }))
    : []
  const current = props.card.assigned_to_id
  return current && !items.some(item => item.value === current)
    ? [...items, { value: current, label: 'Former member' }]
    : items
})

async function submit() {
  const { list_id, ...fields } = state
  const saved = await attempt(() => editCard(props.card, {
    ...fields,
    due_date: fields.due_date || null,
    assigned_to_id: fields.assigned_to_id ?? null
  }))
  if (!saved) return
  target = props.lists.find(list => list.id === list_id && list.id !== props.list.id)
  open.value = false
}

// Moving the card redraws it, and this dialog with it, so that waits until the dialog has closed.
let target: BoardList | undefined
function move() {
  const to = target
  target = undefined
  if (to) attempt(() => moveCard(props.card, props.list, to))
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="readonly ? 'Task' : 'Edit task'"
    @after:leave="move"
  >
    <template #body>
      <UForm
        :state="state"
        :disabled="readonly"
        class="space-y-4"
        @submit="submit"
      >
        <UFormField
          label="Title"
          name="title"
          required
        >
          <UInput
            v-model="state.title"
            maxlength="255"
            required
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Description"
          name="description"
        >
          <UTextarea
            v-model="state.description"
            autoresize
            class="w-full"
          />
        </UFormField>
        <UFormField name="is_completed">
          <USwitch
            v-model="state.is_completed"
            label="Completed"
          />
        </UFormField>
        <UFormField
          label="Due date"
          name="due_date"
        >
          <div class="flex gap-2">
            <UInput
              v-model="state.due_date"
              type="datetime-local"
              class="flex-1"
            />
            <UButton
              v-if="state.due_date && !readonly"
              label="Clear"
              color="neutral"
              variant="ghost"
              @click="state.due_date = ''"
            />
          </div>
        </UFormField>
        <template v-if="!readonly">
          <UFormField
            label="Assigned to"
            name="assigned_to_id"
          >
            <USelectMenu
              v-model="state.assigned_to_id"
              :items="people"
              value-key="value"
              placeholder="Nobody"
              clear
              class="w-full"
            />
          </UFormField>
          <UFormField
            label="Column"
            name="list_id"
          >
            <USelect
              v-model="state.list_id"
              :items="columns"
              class="w-full"
            />
          </UFormField>
          <div class="flex justify-end gap-2">
            <DeleteModal
              v-if="isOwner"
              kind="task"
              :name="card.title"
              :action="() => removeCard(list, card)"
            >
              <UButton
                label="Delete"
                color="error"
                variant="ghost"
                class="mr-auto"
              />
            </DeleteModal>
            <UButton
              label="Cancel"
              color="neutral"
              variant="outline"
              @click="open = false"
            />
            <UButton
              type="submit"
              label="Save"
              loading-auto
            />
          </div>
        </template>
      </UForm>
    </template>
  </UModal>
</template>
