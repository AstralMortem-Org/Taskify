<script setup lang="ts">
import type { AuthFormField, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: 'Forgot password' })

const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const fields: AuthFormField[] = [
  { name: 'email', type: 'email', label: 'Email', placeholder: 'john@lennon.com', autocomplete: 'email', required: true }
]

async function onSubmit(event: FormSubmitEvent<{ email: string }>) {
  if (!await attempt(() => api('/auth/password-reset/request', { method: 'POST', body: event.data }))) return
  toast.add({ title: 'If that email is registered, a reset token is on its way.', color: 'success' })
  await navigateTo('/auth/forgot-password/verify')
}
</script>

<template>
  <UAuthForm
    title="Forgot Password"
    description="We'll email you a token to reset your password."
    :fields="fields"
    :submit="{ label: 'Send reset token' }"
    loading-auto
    @submit="onSubmit"
  >
    <template #footer>
      <UButton
        label="Back to log in"
        to="/auth/login"
        variant="link"
        block
      />
    </template>
  </UAuthForm>
</template>
