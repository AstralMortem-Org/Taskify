<script setup lang="ts">
const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const state = reactive({ current_password: '', new_password: '', confirm: '' })
const fields = [
  { name: 'current_password', label: t('auth.currentPassword'), autocomplete: 'current-password' },
  { name: 'new_password', label: t('auth.newPassword'), autocomplete: 'new-password' },
  { name: 'confirm', label: t('auth.confirmNewPassword'), autocomplete: 'new-password' }
] as const

function validate(s: Partial<typeof state>) {
  return newPasswordErrors('new_password', s.new_password, s.confirm)
}

async function onSubmit() {
  const { current_password, new_password } = state
  if (!await attempt(() => api('/auth/change-password', { method: 'POST', body: { current_password, new_password } }))) return
  Object.assign(state, { current_password: '', new_password: '', confirm: '' })
  toast.add({ title: t('profile.passwordChanged'), color: 'success' })
}

// Accounts created through GitHub or Google have no password their owner knows.
async function requestReset() {
  if (!await attempt(() => api('/auth/password-reset/request', { method: 'POST', body: { email: user.value?.email } }))) return
  toast.add({ title: t('profile.tokenSent'), color: 'success' })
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
        :label="t('profile.changePassword')"
        loading-auto
      />
      <UButton
        :label="t('auth.forgot')"
        variant="link"
        loading-auto
        @click="requestReset"
      />
    </div>
  </UForm>
</template>
