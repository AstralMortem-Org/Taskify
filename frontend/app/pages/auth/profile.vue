<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('nav.profile') })

const security = [
  { label: t('profile.changePassword'), slot: 'password' as const },
  { label: t('profile.accounts'), slot: 'oauth' as const },
  { label: t('profile.apiKeys'), slot: 'keys' as const },
  { label: t('profile.mcp'), slot: 'mcp' as const }
]
</script>

<template>
  <UCard class="max-w-4xl">
    <UPageHeader :title="t('nav.profile')" />
    <div class="flex flex-col gap-6">
      <ProfileVerifyEmail />
      <ProfileAvatar />
      <ProfileForm />
      <h2 class="mt-2 text-lg font-bold">
        {{ t('notifications.title') }}
      </h2>
      <ProfileNotifications />
      <h2 class="mt-2 text-lg font-bold">
        {{ t('profile.security') }}
      </h2>
      <UAccordion :items="security">
        <template #password>
          <ProfilePasswordForm class="px-1 pb-4" />
        </template>
        <template #oauth>
          <ProfileOAuthAccounts class="px-1 pb-4" />
        </template>
        <template #keys>
          <ProfileApiKeys class="px-1 pb-4" />
        </template>
        <template #mcp>
          <ProfileMcp class="px-1 pb-4" />
        </template>
      </UAccordion>
    </div>
  </UCard>
</template>
