<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useSeoMeta({ title: t('auth.signingIn') })

const route = useRoute()
const { completeOAuth } = useAuth()
const error = ref('')

onMounted(async () => {
  const { code, state } = route.query
  try {
    const target = await completeOAuth(route.params.provider as string, String(code ?? ''), String(state ?? ''))
    await navigateTo(target, { replace: true })
  } catch (err) {
    error.value = apiErrorMessage(err, t('auth.oauthFailed'))
  }
})
</script>

<template>
  <div class="flex flex-col items-center gap-4 text-center">
    <template v-if="error">
      <p role="alert">
        {{ error }}
      </p>
      <UButton
        :label="t('auth.backToLogIn')"
        to="/auth/login"
      />
    </template>
    <template v-else>
      <UIcon
        name="i-lucide-loader-circle"
        class="size-8 animate-spin text-primary"
      />
      <p>{{ t('auth.signingYouIn') }}</p>
    </template>
  </div>
</template>
