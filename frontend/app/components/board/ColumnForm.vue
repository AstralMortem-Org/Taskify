<script setup lang="ts">
import type { BoardList } from '~/types/api'

const props = defineProps<{ list: BoardList }>()
const open = defineModel<boolean>('open', { default: false })
const { editList } = useBoard()
const attempt = useErrorToast()
const formId = useId()

function saved() {
  const { title, category = 'todo', card_limit = null } = props.list
  return { title, category, card_limit }
}
const state = reactive(saved())
watch(open, isOpen => isOpen && Object.assign(state, saved()))

async function submit() {
  if (await attempt(() => editList(props.list, state))) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    title="Column settings"
    :ui="{ footer: 'justify-end' }"
  >
    <template #body>
      <UForm
        :id="formId"
        :state="state"
        class="flex flex-col gap-4"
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
          label="Stage"
          name="category"
          help="Cards moved to a “Done” column are completed, and reopened when they leave it."
        >
          <USelect
            v-model="state.category"
            :items="toItems(listCategories)"
            :icon="listCategories[state.category].icon"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Card limit"
          name="card_limit"
          help="The column shows when it holds more cards. Leave it empty for no limit."
        >
          <UInputNumber
            v-model="state.card_limit"
            :min="1"
            :max="999"
            placeholder="No limit"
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
        label="Save"
      />
    </template>
  </UModal>
</template>
