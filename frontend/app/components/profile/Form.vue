<script setup lang="ts">
import type { User } from '~/types/api'

const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const state = reactive({
  full_name: user.value?.full_name ?? '',
  email: user.value?.email ?? '',
  username: user.value?.username ?? ''
})

async function onSubmit() {
  const saved = await attempt(async () => {
    user.value = await api<User>('/auth/me', { method: 'PATCH', body: state })
  })
  if (saved) toast.add({ title: t('profile.saved'), color: 'success' })
}
</script>

<template>
  <UForm
    :state="state"
    class="space-y-4"
    @submit="onSubmit"
  >
    <UFormField
      :label="t('auth.fullName')"
      name="full_name"
    >
      <UInput
        v-model="state.full_name"
        autocomplete="name"
        maxlength="255"
        class="w-full"
      />
    </UFormField>
    <div class="grid gap-4 sm:grid-cols-2">
      <UFormField
        :label="t('auth.email')"
        name="email"
        required
      >
        <UInput
          v-model="state.email"
          type="email"
          autocomplete="email"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField
        :label="t('auth.username')"
        name="username"
        required
      >
        <UInput
          v-model="state.username"
          autocomplete="username"
          maxlength="255"
          required
          class="w-full"
        />
      </UFormField>
    </div>
    <UButton
      type="submit"
      :label="t('common.save')"
      loading-auto
    />
  </UForm>
</template>
