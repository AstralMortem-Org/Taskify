<script setup lang="ts">
const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

async function send() {
  if (await attempt(() => api('/auth/email-verification/request', { method: 'POST' }))) {
    toast.add({ title: `A confirmation link was sent to ${user.value?.email}`, color: 'success' })
  }
}
</script>

<template>
  <UAlert
    v-if="user && !user.email_verified"
    color="warning"
    variant="subtle"
    icon="i-lucide-mail-warning"
    title="Confirm your email address"
    description="Until then you cannot connect GitHub, and others see your address as not confirmed."
    :actions="[{ label: 'Send confirmation link', color: 'warning', loadingAuto: true, onClick: send }]"
  />
</template>
