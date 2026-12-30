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
    :title="board ? t('board.edit') : t('nav.addBoard')"
  >
    <slot />
    <template #body>
      <UForm
        :state="state"
        class="space-y-4"
        @submit="submit"
      >
        <UFormField
          :label="t('common.title')"
          name="title"
          required
        >
          <UInput
            v-model="state.title"
            :placeholder="t('welcome.myBoard')"
            maxlength="255"
            required
            autofocus
            class="w-full"
          />
        </UFormField>
        <UFormField
          :label="t('board.key')"
          name="key"
          :help="t('board.keyHelp', { example: `${state.key.toUpperCase() || 'ROAD'}-42` })"
        >
          <UInput
            v-model="state.key"
            :placeholder="board ? undefined : t('board.keyAuto')"
            minlength="2"
            maxlength="10"
            :required="!!board"
            class="w-full"
            :ui="{ base: 'uppercase placeholder:normal-case' }"
          />
        </UFormField>
        <UFormField
          :label="t('common.description')"
          name="description"
        >
          <UTextarea
            v-model="state.description"
            :placeholder="t('board.purpose')"
            class="w-full"
          />
        </UFormField>
        <UFormField
          :label="t('board.background')"
          name="background"
        >
          <div class="flex gap-2">
            <ColorButton
              v-model="state.background"
              :label="state.background || t('board.chooseColor')"
            />
            <UButton
              v-if="state.background"
              :label="t('common.clear')"
              color="neutral"
              variant="ghost"
              @click="state.background = ''"
            />
          </div>
        </UFormField>
        <UFormField
          v-if="canMove"
          :label="t('common.workspace')"
          name="workspace_id"
          :help="state.workspace_id === board?.workspace_id ? undefined : t('board.moveHelp')"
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
          :label="t('board.open')"
          :description="t('board.openText')"
        />
        <div class="flex justify-end gap-2">
          <UButton
            :label="t('common.cancel')"
            color="neutral"
            variant="outline"
            @click="open = false"
          />
          <UButton
            type="submit"
            :label="board ? t('common.save') : t('common.create')"
            loading-auto
          />
        </div>
      </UForm>
    </template>
  </UModal>
</template>
