<script setup lang="ts">
const { startOAuth } = useAuth()
const route = useRoute()
const attempt = useErrorToast()
</script>

<template>
  <UButton
    label="GitHub"
    icon="i-simple-icons-github"
    size="xl"
    variant="outline"
    block
    loading-auto
    @click="() => attempt(() => startOAuth('github', safeRedirect(route.query.redirect)))"
  />
</template>
