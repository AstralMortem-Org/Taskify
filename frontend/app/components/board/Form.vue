<script setup lang="ts">
import type { Board } from '~/types/api'

// Creates a board, or edits the given one.
const props = defineProps<{ board?: Board }>()
const open = defineModel<boolean>('open', { default: false })
const { create, edit } = useBoards()
const attempt = useErrorToast()

const state = reactive({ title: '', key: '', description: '', background: '' })
watch(open, () => Object.assign(state, {
  title: props.board?.title ?? '',
  key: props.board?.key ?? '',
  description: props.board?.description ?? '',
  background: props.board?.background ?? ''
}), { immediate: true })

async function submit() {
  const { board } = props
  const fields = { title: state.title, key: state.key || null, description: state.description || null, background: state.background || null }
  const done = await attempt(async () => {
    if (board) await edit(board.id, fields)
    else await navigateTo(`/boards/${(await create(fields)).id}`)
  })
  if (done) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="board ? 'Edit board' : 'Add board'"
  >
    <slot />
    <template #body>
      <UForm
        :state="state"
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
            placeholder="My board"
            maxlength="255"
            required
            autofocus
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Key"
          name="key"
          :help="`Starts every card key, as in ${state.key.toUpperCase() || 'ROAD'}-42.`"
        >
          <UInput
            v-model="state.key"
            :placeholder="board ? undefined : 'Taken from the title'"
            minlength="2"
            maxlength="10"
            :required="!!board"
            class="w-full"
            :ui="{ base: 'uppercase placeholder:normal-case' }"
          />
        </UFormField>
        <UFormField
          label="Description"
          name="description"
        >
          <UTextarea
            v-model="state.description"
            placeholder="What is this board for?"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Background color"
          name="background"
        >
          <div class="flex gap-2">
            <UPopover>
              <UButton
                :label="state.background || 'Choose color'"
                color="neutral"
                variant="outline"
              >
                <template #leading>
                  <span
                    :style="{ backgroundColor: state.background || 'white' }"
                    class="size-4 rounded-full ring ring-accented"
                  />
                </template>
              </UButton>
              <template #content>
                <UColorPicker
                  v-model="state.background"
                  class="p-2"
                />
              </template>
            </UPopover>
            <UButton
              v-if="state.background"
              label="Clear"
              color="neutral"
              variant="ghost"
              @click="state.background = ''"
            />
          </div>
        </UFormField>
        <div class="flex justify-end gap-2">
          <UButton
            label="Cancel"
            color="neutral"
            variant="outline"
            @click="open = false"
          />
          <UButton
            type="submit"
            :label="board ? 'Save' : 'Create'"
            loading-auto
          />
        </div>
      </UForm>
    </template>
  </UModal>
</template>
