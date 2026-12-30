<script setup lang="ts">
import type { AuthFormField, FormError, FormSubmitEvent } from '@nuxt/ui'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useSeoMeta({ title: 'Sign up' })

const auth = useAuth()
const attempt = useErrorToast()

interface SignUp { email: string, username: string, full_name?: string, password: string, confirm: string }

const fields: AuthFormField[] = [
  { name: 'email', type: 'email', label: 'Email', placeholder: 'john@lennon.com', autocomplete: 'email', required: true },
  { name: 'username', type: 'text', label: 'Username', placeholder: 'john88', autocomplete: 'username', required: true, maxlength: 255 },
  { name: 'full_name', type: 'text', label: 'Full name', placeholder: 'John Lennon', autocomplete: 'name', maxlength: 255 },
  { name: 'password', type: 'password', label: 'Password', placeholder: 'At least 6 characters', autocomplete: 'new-password', required: true },
  { name: 'confirm', type: 'password', label: 'Confirm password', placeholder: 'Password', autocomplete: 'new-password', required: true }
]

function validate(state: Partial<SignUp>): FormError[] {
  return newPasswordErrors('password', state.password, state.confirm)
}

async function onSubmit(event: FormSubmitEvent<SignUp>) {
  const { email, username, full_name = '', password } = event.data
  if (await attempt(() => auth.register({ email, username, full_name, password }))) await navigateTo('/welcome')
}
</script>

<template>
  <UAuthForm
    title="Sign Up"
    :fields="fields"
    :validate="validate"
    :validate-on="['input']"
    :submit="{ label: 'Sign Up' }"
    loading-auto
    @submit="onSubmit"
  >
    <template #footer>
      <UButton
        label="Log In"
        to="/auth/login"
        variant="link"
        block
      />
    </template>
  </UAuthForm>
</template>
