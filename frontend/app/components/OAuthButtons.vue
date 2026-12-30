<script setup lang="ts">
const { startOAuth } = useAuth()
const route = useRoute()
const attempt = useErrorToast()
</script>

<template>
  <div class="grid grid-cols-2 gap-3">
    <UButton
      v-for="({ label, icon }, provider) in oauthProviders"
      :key="provider"
      :label="label"
      :icon="icon"
      size="xl"
      variant="outline"
      block
      loading-auto
      @click="() => attempt(() => startOAuth(provider, safeRedirect(route.query.redirect)))"
    />
  </div>
</template>
