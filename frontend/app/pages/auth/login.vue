<script setup lang="ts">
import type { AuthFormField, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: 'Log in' })

const auth = useAuth()
const attempt = useErrorToast()
const route = useRoute()

const fields: AuthFormField[] = [
  { name: 'login', type: 'text', label: 'Email or username', placeholder: 'john@lennon.com', autocomplete: 'username', required: true },
  { name: 'password', type: 'password', label: 'Password', placeholder: 'Password', autocomplete: 'current-password', required: true }
]

async function onSubmit(event: FormSubmitEvent<{ login: string, password: string }>) {
  if (await attempt(() => auth.login(event.data))) await navigateTo(safeRedirect(route.query.redirect))
}
</script>

<template>
  <UAuthForm
    title="Log In"
    :fields="fields"
    :submit="{ label: 'Log In' }"
    loading-auto
    @submit="onSubmit"
  >
    <template #password-hint>
      <ULink
        to="/auth/forgot-password"
        class="font-medium text-primary"
      >Forgot password?</ULink>
    </template>
    <template #footer>
      <div class="flex flex-col gap-4">
        <UButton
          label="Sign Up"
          :to="{ path: '/auth/signup', query: route.query }"
          variant="link"
          block
        />
        <USeparator label="OR" />
        <GitHubButton />
      </div>
    </template>
  </UAuthForm>
</template>
