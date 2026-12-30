<script setup lang="ts">
import type { DevLink } from '~/types/api'

const { detail } = useCard()

function look(link: DevLink) {
  if (link.kind === 'commit') return { icon: 'i-lucide-git-commit-horizontal', label: 'Commit' }
  if (link.state === 'merged') return { icon: 'i-lucide-git-merge', label: 'Merged' }
  if (link.state === 'closed') return { icon: 'i-lucide-git-pull-request-closed', label: 'Closed' }
  return { icon: 'i-lucide-git-pull-request', label: 'Open' }
}
</script>

<template>
  <section
    v-if="detail?.development.length"
    class="flex flex-col gap-2"
    aria-label="Development"
  >
    <h3 class="font-semibold">
      Development
    </h3>
    <ul class="flex flex-col gap-1">
      <li
        v-for="link in detail.development"
        :key="link.url"
        class="flex items-center gap-2 text-sm"
      >
        <UIcon
          :name="look(link).icon"
          class="size-4 shrink-0"
        />
        <ULink
          :to="link.url"
          target="_blank"
          class="min-w-0 flex-1 truncate font-medium text-primary"
        >
          {{ link.title || link.url }}
        </ULink>
        <UBadge
          :label="look(link).label"
          color="neutral"
          variant="subtle"
        />
      </li>
    </ul>
  </section>
</template>
