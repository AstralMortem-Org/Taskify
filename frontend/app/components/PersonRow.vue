<script setup lang="ts">
import type { Person } from '~/types/api'

defineProps<{ person: Person }>()
</script>

<template>
  <li class="flex items-center gap-3">
    <UserAvatar
      :person="person"
      size="xl"
    />
    <div class="min-w-0 flex-1">
      <p class="truncate font-semibold">
        {{ personName(person) }}
      </p>
      <p class="truncate text-sm text-muted">
        {{ person.email }}
      </p>
    </div>
    <slot />
  </li>
</template>
