<script setup lang="ts">
import type { Board } from '~/types/api'

const open = ref(false)
const { load } = useBoards()
const { workspaces } = useWorkspaces()
const api = useApi()
const attempt = useErrorToast()

const sources = [
  { value: 'trello', label: 'Trello', accept: '.json,application/json', help: t('import.trelloHelp') },
  { value: 'jira', label: 'Jira', accept: '.csv,text/csv', help: t('import.jiraHelp') }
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
    :title="t('import.title')"
    :description="t('import.description')"
  >
    <UButton
      :label="t('import.title')"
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
          :label="t('import.from')"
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
          :label="t('import.file')"
          name="file"
          required
        >
          <UFileUpload
            :key="state.source"
            v-model="state.file"
            :accept="source.accept"
            :label="t('import.choose')"
            :description="t('import.limits')"
            layout="list"
            class="w-full"
          />
        </UFormField>
        <UFormField
          :label="t('common.title')"
          name="title"
        >
          <UInput
            v-model="state.title"
            :placeholder="t('import.asInFile')"
            maxlength="255"
            class="w-full"
          />
        </UFormField>
        <UFormField
          v-if="targets.length > 1"
          :label="t('common.workspace')"
          name="workspace_id"
        >
          <USelect
            v-model="state.workspace_id"
            :items="targets"
            class="w-full"
          />
        </UFormField>
        <p class="text-sm text-muted">
          {{ t('import.note') }}
        </p>
        <div class="flex justify-end gap-2">
          <UButton
            :label="t('common.cancel')"
            color="neutral"
            variant="outline"
            @click="open = false"
          />
          <UButton
            type="submit"
            :label="t('import.submit')"
            loading-auto
            :disabled="!state.file"
          />
        </div>
      </UForm>
    </template>
  </UModal>
</template>
