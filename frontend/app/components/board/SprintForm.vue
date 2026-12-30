<script setup lang="ts">
import type { Sprint } from '~/types/api'

const props = defineProps<{ sprint: Sprint, start?: boolean }>()
const open = defineModel<boolean>('open', { default: false })
const { editSprint } = useBoard()
const attempt = useErrorToast()
const formId = useId()

const state = reactive({ name: '', goal: '', start_date: '', end_date: '' })
watch(open, (isOpen) => {
  if (!isOpen) return
  const { name, goal, start_date, end_date } = props.sprint
  const first = start_date ?? (props.start ? toDay(new Date()) : '')
  Object.assign(state, { name, goal, start_date: first, end_date: end_date ?? (props.start ? addDays(first, 14) : '') })
})

function validate() {
  return state.start_date && state.end_date && state.end_date < state.start_date
    ? [{ name: 'end_date', message: 'The sprint cannot end before it starts' }]
    : []
}

async function submit() {
  const body = { ...state, start_date: state.start_date || null, end_date: state.end_date || null }
  if (await attempt(() => editSprint(props.sprint, body, props.start))) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="start ? 'Start sprint' : 'Edit sprint'"
    :ui="{ footer: 'justify-end' }"
  >
    <template #body>
      <UForm
        :id="formId"
        :state="state"
        :validate="validate"
        class="flex flex-col gap-4"
        @submit="submit"
      >
        <UFormField
          label="Name"
          name="name"
          required
        >
          <UInput
            v-model="state.name"
            maxlength="255"
            required
            class="w-full"
          />
        </UFormField>
        <div class="grid grid-cols-2 gap-4">
          <UFormField
            label="Starts"
            name="start_date"
          >
            <UInput
              v-model="state.start_date"
              type="date"
              class="w-full"
            />
          </UFormField>
          <UFormField
            label="Ends"
            name="end_date"
          >
            <UInput
              v-model="state.end_date"
              type="date"
              class="w-full"
            />
          </UFormField>
        </div>
        <UFormField
          label="Goal"
          name="goal"
        >
          <UTextarea
            v-model="state.goal"
            maxlength="1000"
            autoresize
            class="w-full"
          />
        </UFormField>
      </UForm>
    </template>
    <template #footer>
      <UButton
        label="Cancel"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        type="submit"
        :form="formId"
        :label="start ? 'Start' : 'Save'"
      />
    </template>
  </UModal>
</template>
