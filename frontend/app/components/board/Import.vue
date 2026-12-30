<script setup lang="ts">
import type { Board } from '~/types/api'

const open = ref(false)
const { load } = useBoards()
const { workspaces } = useWorkspaces()
const api = useApi()
const attempt = useErrorToast()

const sources = [
  { value: 'trello', label: 'Trello', accept: '.json,application/json', help: 'In Trello open the board menu, then Print, export and share, Export as JSON.' },
  { value: 'jira', label: 'Jira', accept: '.csv,text/csv', help: 'In Jira search for the issues, then Export, Export CSV (all fields).' }
]
const targets = computed(() => (workspaces.value ?? [])
  .filter(workspace => workspace.role !== 'viewer')
  .map(workspace => ({ label: workspace.name, value: workspace.id })))
const state = reactive({ source: 'trello', file: null as File | null, title: '', workspace_id: undefined as string | undefined })
const source = computed(() => sources.find(item => item.value === state.source)!)

watch(open, (isOpen) => {
  if (isOpen) Object.assign(state, { file: null, title: '', workspace_id: targets.value[0]?.value })
})
watch(() => state.source, () => {
  state.file = null
})

async function submit() {
  const body = new FormData()
  body.append('source', state.source)
  body.append('file', state.file!)
  if (state.title.trim()) body.append('title', state.title.trim())
  if (state.workspace_id) body.append('workspace_id', state.workspace_id)
  const done = await attempt(async () => {
    const board = await api<Board>('/boards/import', { method: 'POST', body })
    await load()
    await navigateTo(`/boards/${board.id}`)
  })
  if (done) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    title="Import a board"
    description="Always makes a new board, which only you and the workspace admins can open at first."
  >
    <UButton
      label="Import a board"
      icon="i-lucide-import"
      color="neutral"
      variant="outline"
      block
    />
    <template #body>
      <UForm
        :state="state"
        class="space-y-4"
        @submit="submit"
      >
        <UFormField
          label="From"
          name="source"
          :help="source.help"
        >
          <USelect
            v-model="state.source"
            :items="sources"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="File"
          name="file"
          required
        >
          <UFileUpload
            :key="state.source"
            v-model="state.file"
            :accept="source.accept"
            label="Choose the exported file"
            description="Up to 20 MB and 5000 cards"
            layout="list"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="Title"
          name="title"
        >
          <UInput
            v-model="state.title"
            placeholder="As in the file"
            maxlength="255"
            class="w-full"
          />
        </UFormField>
        <UFormField
          v-if="targets.length > 1"
          label="Workspace"
          name="workspace_id"
        >
          <USelect
            v-model="state.workspace_id"
            :items="targets"
            class="w-full"
          />
        </UFormField>
        <p class="text-sm text-muted">
          People, attachments and links between cards are not imported. Comments are added in your name.
        </p>
        <div class="flex justify-end gap-2">
          <UButton
            label="Cancel"
            color="neutral"
            variant="outline"
            @click="open = false"
          />
          <UButton
            type="submit"
            label="Import"
            loading-auto
            :disabled="!state.file"
          />
        </div>
      </UForm>
    </template>
  </UModal>
</template>
