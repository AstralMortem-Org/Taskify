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
    :label="t('profile.emailMe')"
    :description="user.email_verified ? t('profile.emailMeText') : t('profile.emailMeLater')"
    @update:model-value="save"
  />
</template>
