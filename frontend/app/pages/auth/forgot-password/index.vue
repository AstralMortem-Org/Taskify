<script setup lang="ts">
import type { AuthFormField, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: t('auth.forgotTitle') })

const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const fields: AuthFormField[] = [
  { name: 'email', type: 'email', label: t('auth.email'), placeholder: 'john@lennon.com', autocomplete: 'email', required: true }
]

async function onSubmit(event: FormSubmitEvent<{ email: string }>) {
  if (!await attempt(() => api('/auth/password-reset/request', { method: 'POST', body: event.data }))) return
  toast.add({ title: t('auth.linkSent'), color: 'success' })
  await navigateTo('/auth/forgot-password/verify')
}
</script>

<template>
  <UAuthForm
    :description="t('auth.forgotText')"
    :fields="fields"
    :submit="{ label: t('auth.sendLink') }"
    loading-auto
    @submit="onSubmit"
  >
    <template #title>
      <h1>{{ t('auth.forgotTitle') }}</h1>
    </template>
    <template #footer>
      <UButton
        :label="t('auth.backToLogIn')"
        to="/auth/login"
        variant="link"
        block
      />
    </template>
  </UAuthForm>
</template>
