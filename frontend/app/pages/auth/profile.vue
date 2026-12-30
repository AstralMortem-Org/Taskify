<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Profile' })

const security = [
  { label: 'Change password', slot: 'password' as const },
  { label: 'Connected accounts', slot: 'oauth' as const },
  { label: 'API keys', slot: 'keys' as const },
  { label: 'AI assistants (MCP)', slot: 'mcp' as const }
]
</script>

<template>
  <UCard class="rounded-4xl">
    <div class="flex flex-col gap-6 p-2">
      <h1 class="sr-only">
        Profile
      </h1>
      <USeparator label="Profile info" />
      <ProfileVerifyEmail />
      <ProfileAvatar />
      <ProfileForm />
      <USeparator label="Notifications" />
      <ProfileNotifications />
      <USeparator label="Security" />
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
