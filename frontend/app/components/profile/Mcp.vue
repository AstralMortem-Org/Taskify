<script setup lang="ts">
import type { User } from '~/types/api'

const { user } = useAuth()
const api = useApi()
const attempt = useErrorToast()

const address = apiAddress('/mcp')
const command = `claude mcp add --transport http taskify ${address} --header "Authorization: Bearer YOUR_KEY"`

function save(mcp_enabled: boolean) {
  return attempt(async () => {
    user.value = await api<User>('/auth/me', { method: 'PATCH', body: { mcp_enabled } })
  })
}
</script>

<template>
  <div
    v-if="user"
    class="flex flex-col gap-4"
  >
    <USwitch
      :model-value="user.mcp_enabled"
      :label="t('profile.mcpSwitch')"
      :description="t('profile.mcpText')"
      @update:model-value="save"
    />
    <template v-if="user.mcp_enabled">
      <CopyField
        :label="t('profile.mcpAddress')"
        :value="address"
      />
      <CopyField
        :label="t('profile.mcpCommand')"
        :value="command"
        :help="t('profile.mcpHelp')"
      />
    </template>
  </div>
</template>
