<script setup lang="ts">
const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const state = reactive({ current_password: '', new_password: '', confirm: '' })
const fields = [
  { name: 'current_password', label: 'Current password', autocomplete: 'current-password' },
  { name: 'new_password', label: 'New password', autocomplete: 'new-password' },
  { name: 'confirm', label: 'Confirm new password', autocomplete: 'new-password' }
] as const

function validate(s: Partial<typeof state>) {
  return newPasswordErrors('new_password', s.new_password, s.confirm)
}

async function onSubmit() {
  const { current_password, new_password } = state
  if (!await attempt(() => api('/auth/change-password', { method: 'POST', body: { current_password, new_password } }))) return
  Object.assign(state, { current_password: '', new_password: '', confirm: '' })
  toast.add({ title: 'Password changed', color: 'success' })
}

// Accounts created through GitHub have no password their owner knows.
async function requestReset() {
  if (!await attempt(() => api('/auth/password-reset/request', { method: 'POST', body: { email: user.value?.email } }))) return
  toast.add({ title: 'A reset token is on its way to your email.', color: 'success' })
  await navigateTo('/auth/forgot-password/verify')
}
</script>

<template>
  <UForm
    :state="state"
    :validate="validate"
    :validate-on="['input']"
    class="max-w-sm space-y-4"
    @submit="onSubmit"
  >
    <UFormField
      v-for="field in fields"
      :key="field.name"
      :label="field.label"
      :name="field.name"
      required
    >
      <UInput
        v-model="state[field.name]"
        type="password"
        :autocomplete="field.autocomplete"
        required
        class="w-full"
      />
    </UFormField>
    <div class="flex flex-wrap gap-2">
      <UButton
        type="submit"
        label="Change password"
        loading-auto
      />
      <UButton
        label="Forgot password?"
        variant="link"
        loading-auto
        @click="requestReset"
      />
    </div>
  </UForm>
</template>
