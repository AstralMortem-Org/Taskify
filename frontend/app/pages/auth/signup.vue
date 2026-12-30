<script setup lang="ts">
import type { AuthFormField, FormError, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: t('auth.signUp') })

const auth = useAuth()
const attempt = useErrorToast()
const route = useRoute()

interface SignUp { email: string, username: string, full_name?: string, password: string, confirm: string }

const fields: AuthFormField[] = [
  { name: 'email', type: 'email', label: t('auth.email'), placeholder: 'john@lennon.com', autocomplete: 'email', required: true },
  { name: 'username', type: 'text', label: t('auth.username'), placeholder: 'john88', autocomplete: 'username', required: true, maxlength: 255 },
  { name: 'full_name', type: 'text', label: t('auth.fullName'), placeholder: 'John Lennon', autocomplete: 'name', maxlength: 255 },
  { name: 'password', type: 'password', label: t('auth.password'), placeholder: t('auth.minLength', { count: 6 }), autocomplete: 'new-password', required: true },
  { name: 'confirm', type: 'password', label: t('auth.confirmPassword'), placeholder: t('auth.password'), autocomplete: 'new-password', required: true }
]

function validate(state: Partial<SignUp>): FormError[] {
  return newPasswordErrors('password', state.password, state.confirm)
}

async function onSubmit(event: FormSubmitEvent<SignUp>) {
  const { email, username, full_name = '', password } = event.data
  if (!await attempt(() => auth.register({ email, username, full_name, password }))) return
  const target = safeRedirect(route.query.redirect)
  await navigateTo(target === '/' ? '/welcome' : target) // the home page has nothing to show yet
}
</script>

<template>
  <UAuthForm
    :fields="fields"
    :validate="validate"
    :validate-on="['input']"
    :submit="{ label: t('auth.signUp') }"
    loading-auto
    @submit="onSubmit"
  >
    <template #title>
      <h1>{{ t('auth.signUp') }}</h1>
    </template>
    <template #footer>
      <UButton
        :label="t('auth.haveAccount')"
        :to="{ path: '/auth/login', query: route.query }"
        variant="link"
        block
      />
    </template>
  </UAuthForm>
</template>
