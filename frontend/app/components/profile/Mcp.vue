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
      label="Let AI assistants use my boards"
      description="They connect over MCP with one of your API keys. A read-only key lets them look but not change anything. They cannot delete."
      @update:model-value="save"
    />
    <template v-if="user.mcp_enabled">
      <CopyField
        label="Server address"
        :value="address"
      />
      <CopyField
        label="Command for Claude Code"
        :value="command"
        help="Put an API key in place of YOUR_KEY. Other assistants need the address and the header Authorization: Bearer YOUR_KEY."
      />
    </template>
  </div>
</template>
