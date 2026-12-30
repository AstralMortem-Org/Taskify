<script setup lang="ts">
import type { User } from '~/types/api'

const { user } = useAuth()
const api = useApi()
const attempt = useErrorToast()

function save(email_notifications: boolean) {
  return attempt(async () => {
    user.value = await api<User>('/auth/me', { method: 'PATCH', body: { email_notifications } })
  })
}
</script>

<template>
  <USwitch
    v-if="user"
    :model-value="user.email_notifications"
    label="Email me what I have not read"
    :description="user.email_verified ? 'Mentions, assignments, due dates and changes to cards you watch.' : 'Starts once your email address is confirmed.'"
    @update:model-value="save"
  />
</template>
