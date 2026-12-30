<script setup lang="ts">
import type { ApiToken, NewApiToken } from '~/types/api'

const api = useApi()
const attempt = useErrorToast()
const tokens = ref<ApiToken[]>()
const made = ref<NewApiToken>()
const name = ref('')

onMounted(() => attempt(async () => {
  tokens.value = await api<ApiToken[]>('/auth/me/tokens')
}))

function add() {
  return attempt(async () => {
    made.value = await api<NewApiToken>('/auth/me/tokens', { method: 'POST', body: { name: name.value } })
    tokens.value?.push(made.value)
    name.value = ''
  })
}

async function revoke(token: ApiToken) {
  await api(`/auth/me/tokens/${token.id}`, { method: 'DELETE' })
  tokens.value = tokens.value?.filter(item => item.id !== token.id)
  if (made.value?.id === token.id) made.value = undefined
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <p class="text-sm text-muted">
      A token lets a script do what you can do with your boards. It cannot change your account.
      Send it as <code>Authorization: Bearer</code>.
    </p>
    <CopyField
      v-if="made"
      :label="`Token ${made.name}`"
      :value="made.token"
      help="Copy it now: it is not shown again."
    />
    <ul class="flex flex-col gap-3">
      <li
        v-for="token in tokens"
        :key="token.id"
        class="flex items-center gap-3"
      >
        <span class="flex min-w-0 flex-1 flex-col">
          <span class="truncate">{{ token.name }}</span>
          <span class="text-sm text-muted">{{ token.last_used_at ? `Last used ${formatMoment(token.last_used_at)}` : 'Never used' }}</span>
        </span>
        <DeleteModal
          kind="API token"
          verb="Revoke"
          :name="token.name"
          note="Scripts that use it stop working."
          :action="() => revoke(token)"
        >
          <UButton
            label="Revoke"
            color="error"
            variant="ghost"
            :aria-label="`Revoke ${token.name}`"
          />
        </DeleteModal>
      </li>
    </ul>
    <form
      class="flex gap-2"
      @submit.prevent="add"
    >
      <UInput
        v-model="name"
        placeholder="What is it for?"
        aria-label="Name of the new token"
        maxlength="255"
        class="flex-1"
      />
      <UButton
        type="submit"
        label="Create token"
        :disabled="!name.trim()"
      />
    </form>
  </div>
</template>
