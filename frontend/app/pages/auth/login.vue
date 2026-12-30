<script setup lang="ts">
import type { AuthFormField, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: t('auth.logIn') })

const auth = useAuth()
const attempt = useErrorToast()
const route = useRoute()

const fields: AuthFormField[] = [
  { name: 'login', type: 'text', label: t('auth.login'), placeholder: 'john@lennon.com', autocomplete: 'username', required: true },
  { name: 'password', type: 'password', label: t('auth.password'), placeholder: t('auth.password'), autocomplete: 'current-password', required: true }
]

async function onSubmit(event: FormSubmitEvent<{ login: string, password: string }>) {
  if (await attempt(() => auth.login(event.data))) await navigateTo(safeRedirect(route.query.redirect))
}
</script>

<template>
  <UAuthForm
    :fields="fields"
    :submit="{ label: t('auth.logIn') }"
    loading-auto
    @submit="onSubmit"
  >
    <template #title>
      <h1>{{ t('auth.logIn') }}</h1>
    </template>
    <template #password-hint>
      <ULink
        to="/auth/forgot-password"
        class="font-medium text-primary"
      >{{ t('auth.forgot') }}</ULink>
    </template>
    <template #footer>
      <div class="flex flex-col gap-4">
        <UButton
          :label="t('auth.noAccount')"
          :to="{ path: '/auth/signup', query: route.query }"
          variant="link"
          block
        />
        <USeparator :label="t('auth.or')" />
        <GitHubButton />
      </div>
    </template>
  </UAuthForm>
</template>
