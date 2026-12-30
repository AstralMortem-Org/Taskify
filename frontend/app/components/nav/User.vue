<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'

const { user, logout } = useAuth()
const languages = useLanguages()
const themes = useThemes()

const items = computed<DropdownMenuItem[][]>(() => [
  [
    { label: t('nav.profile'), icon: 'i-lucide-user', to: '/auth/profile' },
    { label: t('common.language'), icon: 'i-lucide-languages', children: languages.value },
    { label: t('common.theme'), icon: 'i-lucide-sun-moon', children: themes.value }
  ],
  [{ label: t('nav.logOut'), icon: 'i-lucide-log-out', color: 'error', onSelect: () => logout() }]
])
</script>

<template>
  <UDropdownMenu
    v-if="user"
    :items="items"
    :content="{ align: 'start', side: 'top' }"
  >
    <UButton
      color="neutral"
      variant="ghost"
      block
      trailing-icon="i-lucide-chevrons-up-down"
      class="justify-start p-1.5 text-left"
    >
      <UUser
        :name="personName(user)"
        :description="user.email"
        :avatar="{ src: avatarSrc(user), alt: personName(user) }"
        size="md"
        class="min-w-0 flex-1"
        :ui="{ wrapper: 'min-w-0', name: 'truncate', description: 'truncate font-normal' }"
      />
    </UButton>
  </UDropdownMenu>
</template>
