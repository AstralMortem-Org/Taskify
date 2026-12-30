<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useSeoMeta({ title: t('auth.confirmEmail') })

const route = useRoute()
const api = useApi()
const { fetchUser } = useAuth()
const state = ref<'checking' | 'done' | 'failed'>('checking')

onMounted(async () => {
  try {
    await api('/auth/email-verification/confirm', { method: 'POST', body: { token: String(route.query.token ?? '') } })
    state.value = 'done'
  } catch {
    state.value = 'failed'
    return
  }
  await fetchUser()
})
</script>

<template>
  <div
    class="flex flex-col items-center gap-4 text-center"
    role="status"
  >
    <UIcon
      v-if="state === 'checking'"
      name="i-lucide-loader-circle"
      class="size-8 animate-spin text-primary"
    />
    <template v-else>
      <p>
        {{ state === 'done' ? t('auth.emailConfirmed') : t('auth.emailLinkExpired') }}
      </p>
      <UButton
        :label="state === 'done' ? t('auth.continue') : t('auth.goToProfile')"
        :to="state === 'done' ? '/' : '/auth/profile'"
      />
    </template>
  </div>
</template>
