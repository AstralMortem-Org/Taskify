<script setup lang="ts">
import type { AvatarProps } from '@nuxt/ui'
import type { Person } from '~/types/api'

defineProps<{ person: Person, size?: AvatarProps['size'] }>()
</script>

<template>
  <UAvatar
    :src="avatarSrc(person)"
    :alt="personName(person)"
    :size="size"
  />
</template>
