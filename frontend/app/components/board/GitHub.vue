<script setup lang="ts">
import type { GitHubConnection } from '~/types/api'

const connection = defineModel<GitHubConnection | null>({ required: true })
const { board } = useBoard()
const api = useApi()
const attempt = useErrorToast()

const path = computed(() => `/boards/${board.value!.id}/github`)

async function connect() {
  connection.value = await api<GitHubConnection>(path.value, { method: 'PUT' })
}

async function disconnect() {
  await api(path.value, { method: 'DELETE' })
  connection.value = null
}
</script>

<template>
  <div class="flex flex-col gap-4 pt-2">
    <p>
      Pull requests and commits that name a card, as in <strong>{{ board?.key }}-42</strong>, show on that card.
      A pull request can name it in its title, description or branch.
    </p>
    <template v-if="connection">
      <CopyField
        label="Payload URL"
        :value="apiAddress(`/github/${connection.id}`)"
      />
      <CopyField
        v-if="connection.secret"
        label="Secret"
        :value="connection.secret"
        help="Copy it now: it is not shown again."
      />
      <p class="text-sm text-muted">
        On GitHub open Settings, Webhooks, Add webhook in the repository. Paste these, choose the content type
        application/json, and select the events Pushes and Pull requests.
      </p>
      <div class="flex justify-end gap-2">
        <DeleteModal
          kind="secret"
          verb="Replace"
          name="the secret of this board"
          note="The address changes too. Repositories that use the old ones have to be set up again."
          :action="connect"
        >
          <UButton
            label="New secret"
            color="neutral"
            variant="outline"
          />
        </DeleteModal>
        <DeleteModal
          kind="GitHub"
          verb="Disconnect"
          name="GitHub"
          note="Links that cards already have stay."
          :action="disconnect"
        >
          <UButton
            label="Disconnect"
            color="error"
            variant="ghost"
          />
        </DeleteModal>
      </div>
    </template>
    <UButton
      v-else
      label="Connect GitHub"
      icon="i-simple-icons-github"
      class="self-start"
      loading-auto
      @click="() => attempt(connect)"
    />
  </div>
</template>
