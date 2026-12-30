<script setup lang="ts">
import type { AuthFormField, FormError, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth' })
useSeoMeta({ title: t('auth.reset') })

const api = useApi()
const toast = useToast()
const attempt = useErrorToast()
const route = useRoute()

interface Reset { token: string, new_password: string, confirm: string }

const fields: AuthFormField[] = [
  { name: 'token', type: 'text', label: t('auth.token'), placeholder: t('auth.tokenFrom'), defaultValue: route.query.token as string | undefined, autocomplete: 'off', required: true },
  { name: 'new_password', type: 'password', label: t('auth.newPassword'), placeholder: t('auth.minLength', { count: 6 }), autocomplete: 'new-password', required: true },
  { name: 'confirm', type: 'password', label: t('auth.confirmPassword'), placeholder: t('auth.password'), autocomplete: 'new-password', required: true }
]

function validate(state: Partial<Reset>): FormError[] {
  return newPasswordErrors('new_password', state.new_password, state.confirm)
}

async function onSubmit(event: FormSubmitEvent<Reset>) {
  const body = { token: event.data.token.trim(), new_password: event.data.new_password }
  if (!await attempt(() => api('/auth/password-reset/confirm', { method: 'POST', body }))) return
  toast.add({ title: t('auth.resetDone'), color: 'success' })
  await navigateTo('/auth/login')
}
</script>

<template>
  <UAuthForm
    :title="t('auth.reset')"
    :fields="fields"
    :validate="validate"
    :validate-on="['input']"
    :submit="{ label: t('auth.reset') }"
    loading-auto
    @submit="onSubmit"
  />
</template>
