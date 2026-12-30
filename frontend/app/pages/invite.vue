<script setup lang="ts">
import type { Workspace } from '~/types/api'

definePageMeta({ layout: 'auth', middleware: 'auth' })
useSeoMeta({ title: t('invite.title') })

const route = useRoute()
const api = useApi()
const { user, logout } = useAuth()
const error = ref('')

onMounted(async () => {
  try {
    const { id } = await api<Workspace>('/invitations/accept', { method: 'POST', body: { token: String(route.query.token ?? '') } })
    await navigateTo(`/workspaces/${id}`, { replace: true })
  } catch (err) {
    error.value = apiErrorMessage(err)
  }
})
</script>

<template>
  <div class="flex flex-col items-center gap-4 text-center">
    <template v-if="error">
      <p role="alert">
        {{ error }}.
      </p>
      <p class="text-sm text-muted">
        {{ t('invite.loggedInAs', { email: user?.email ?? '' }) }}
      </p>
      <UButton
        :label="t('invite.otherAccount')"
        variant="outline"
        @click="logout(route.fullPath)"
      />
      <UButton
        :label="t('common.goHome')"
        to="/"
      />
    </template>
    <template v-else>
      <UIcon
        name="i-lucide-loader-circle"
        class="size-8 animate-spin text-primary"
      />
      <p>{{ t('invite.joining') }}</p>
    </template>
  </div>
</template>
