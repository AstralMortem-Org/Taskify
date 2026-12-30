<script setup lang="ts">
const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

async function send() {
  if (await attempt(() => api('/auth/email-verification/request', { method: 'POST' }))) {
    toast.add({ title: t('profile.confirmationSent', { email: user.value!.email }), color: 'success' })
  }
}
</script>

<template>
  <UAlert
    v-if="user && !user.email_verified"
    color="warning"
    variant="subtle"
    icon="i-lucide-mail-warning"
    :title="t('profile.verify')"
    :description="t('profile.verifyText')"
    :actions="[{ label: t('profile.sendConfirmation'), color: 'warning', loadingAuto: true, onClick: send }]"
  />
</template>
