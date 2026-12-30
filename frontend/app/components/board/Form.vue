<script setup lang="ts">
import type { ListedBoard } from '~/types/api'

// Creates a board, or edits the given one.
const props = defineProps<{ board?: ListedBoard, workspaceId?: string }>()
const open = defineModel<boolean>('open', { default: false })
const { create, edit, moveToWorkspace } = useBoards()
const { workspaces } = useWorkspaces()
const attempt = useErrorToast()

const state = reactive({ title: '', key: '', description: '', background: '', workspace_id: undefined as string | undefined, is_shared: true })
watch(open, () => Object.assign(state, {
  title: props.board?.title ?? '',
  key: props.board?.key ?? '',
  description: props.board?.description ?? '',
  background: props.board?.background ?? '',
  workspace_id: props.board?.workspace_id ?? props.workspaceId,
  is_shared: true
}), { immediate: true })

const targets = computed(() => (workspaces.value ?? [])
  .filter(workspace => workspace.role !== 'viewer' || workspace.id === props.board?.workspace_id)
  .map(workspace => ({ label: workspace.name, value: workspace.id })))
// Nobody but those who manage a board can move it, and it has to be from a workspace they are in.
const canMove = computed(() => props.board?.right === 'manage' && targets.value.length > 1 && targets.value.some(item => item.value === props.board!.workspace_id))

async function submit() {
  const { board } = props
  const fields = { title: state.title, key: state.key || null, description: state.description || null, background: state.background || null }
  const done = await attempt(async () => {
    if (!board) {
      const created = await create({ ...fields, workspace_id: state.workspace_id ?? null, is_shared: state.is_shared })
      return navigateTo(`/boards/${created.id}`)
    }
    await edit(board.id, fields)
    if (state.workspace_id && state.workspace_id !== board.workspace_id) await moveToWorkspace(board.id, state.workspace_id)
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
        <UFormField
          v-if="canMove"
          label="Workspace"
          name="workspace_id"
          :help="state.workspace_id === board?.workspace_id ? undefined : 'The board becomes private there. People added to it keep their access.'"
        >
          <USelect
            v-model="state.workspace_id"
            :items="targets"
            class="w-full"
          />
        </UFormField>
        <USwitch
          v-if="!board"
          v-model="state.is_shared"
          label="Open to the workspace"
          description="Otherwise only you, its admins and people you add can open it."
        />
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
