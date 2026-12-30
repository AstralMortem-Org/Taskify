<script setup lang="ts">
import type { AuthFormField, FormError, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth' })
useSeoMeta({ title: 'Reset password' })

const api = useApi()
const toast = useToast()
const attempt = useErrorToast()
const route = useRoute()

interface Reset { token: string, new_password: string, confirm: string }

const fields: AuthFormField[] = [
  { name: 'token', type: 'text', label: 'Reset token', placeholder: 'From the email', defaultValue: route.query.token as string | undefined, autocomplete: 'off', required: true },
  { name: 'new_password', type: 'password', label: 'New password', placeholder: 'At least 6 characters', autocomplete: 'new-password', required: true },
  { name: 'confirm', type: 'password', label: 'Confirm password', placeholder: 'Password', autocomplete: 'new-password', required: true }
]

function validate(state: Partial<Reset>): FormError[] {
  return newPasswordErrors('new_password', state.new_password, state.confirm)
}

async function onSubmit(event: FormSubmitEvent<Reset>) {
  const body = { token: event.data.token.trim(), new_password: event.data.new_password }
  if (!await attempt(() => api('/auth/password-reset/confirm', { method: 'POST', body }))) return
  toast.add({ title: 'Password changed. Log in with your new password.', color: 'success' })
  await navigateTo('/auth/login')
}
</script>

<template>
  <UAuthForm
    title="Reset Password"
    :fields="fields"
    :validate="validate"
    :validate-on="['input']"
    :submit="{ label: 'Reset password' }"
    loading-auto
    @submit="onSubmit"
  />
</template>
