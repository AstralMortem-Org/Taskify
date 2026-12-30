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
  <div class="flex flex-col gap-4 text-sm">
    <i18n-t
      keypath="github.about"
      tag="p"
      scope="global"
    >
      <template #example>
        <strong>{{ board?.key }}-42</strong>
      </template>
    </i18n-t>
    <template v-if="connection">
      <CopyField
        :label="t('github.payloadUrl')"
        :value="apiAddress(`/github/${connection.id}`)"
      />
      <CopyField
        v-if="connection.secret"
        :label="t('common.secret')"
        :value="connection.secret"
        :help="t('common.copyNow')"
      />
      <p class="text-sm text-muted">
        {{ t('github.setup') }}
      </p>
      <div class="flex justify-end gap-2">
        <DeleteModal
          :title="t('github.replaceTitle')"
          question="confirm.replaceSecret"
          :confirm="t('github.replace')"
          :name="board!.title"
          :note="t('github.replaceNote')"
          :action="connect"
        >
          <UButton
            :label="t('github.newSecret')"
            color="neutral"
            variant="outline"
          />
        </DeleteModal>
        <DeleteModal
          :title="t('github.disconnectTitle')"
          question="confirm.disconnect"
          :confirm="t('github.disconnect')"
          name="GitHub"
          :note="t('github.disconnectNote')"
          :action="disconnect"
        >
          <UButton
            :label="t('github.disconnect')"
            color="error"
            variant="ghost"
          />
        </DeleteModal>
      </div>
    </template>
    <UButton
      v-else
      :label="t('github.connect')"
      icon="i-simple-icons-github"
      class="self-start"
      loading-auto
      @click="() => attempt(connect)"
    />
  </div>
</template>
