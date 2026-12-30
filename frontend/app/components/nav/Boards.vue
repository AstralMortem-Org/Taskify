<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'

const { user, logout } = useAuth()
const { boards, load } = useBoards()
const attempt = useErrorToast()

const items: DropdownMenuItem[][] = [
  [{ label: 'Profile', icon: 'i-lucide-user', to: '/auth/profile' }],
  [{ label: 'Log out', icon: 'i-lucide-log-out', color: 'error', onSelect: () => logout() }]
]

const sections = computed(() => [
  { label: 'My Boards', boards: boards.value?.owned, canCreate: true, empty: 'No boards yet' },
  { label: 'Joined Boards', boards: boards.value?.joined, canCreate: false, empty: 'Nobody has shared a board with you yet' }
])

onMounted(() => attempt(load))
</script>

<template>
  <nav
    aria-label="Boards"
    class="flex flex-col gap-6"
  >
    <UDropdownMenu
      v-if="user"
      :items="items"
    >
      <button
        type="button"
        class="flex cursor-pointer items-center gap-3 rounded-lg text-left outline-primary focus-visible:outline-2"
      >
        <UserAvatar
          :person="user"
          size="3xl"
        />
        <span class="flex min-w-0 flex-col">
          <span class="truncate font-semibold">{{ personName(user) }}</span>
          <span class="truncate text-sm text-muted">{{ user.email }}</span>
        </span>
      </button>
    </UDropdownMenu>

    <UCollapsible
      v-for="section in sections"
      :key="section.label"
      default-open
    >
      <template #default="{ open }">
        <button
          type="button"
          class="flex w-full cursor-pointer items-center justify-between rounded-md text-xl font-bold outline-primary focus-visible:outline-2"
        >
          {{ section.label }}
          <UIcon :name="open ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'" />
        </button>
      </template>
      <template #content>
        <ul class="flex flex-col gap-1 pt-2">
          <li
            v-for="board in section.boards"
            :key="board.id"
            class="flex items-center gap-1"
          >
            <ULink
              :to="`/boards/${board.id}`"
              class="flex-1 truncate rounded-md p-2 font-medium hover:bg-elevated"
              active-class="bg-primary/10 text-primary"
            >
              {{ board.title }}
            </ULink>
            <BoardActions :board="board" />
          </li>
          <li v-if="!section.boards">
            <USkeleton class="h-9" />
          </li>
          <li
            v-else-if="!section.boards.length"
            class="p-2 text-sm text-muted"
          >
            {{ section.empty }}
          </li>
          <li v-if="section.canCreate">
            <BoardForm>
              <UButton
                label="Add board"
                icon="i-lucide-plus"
                variant="ghost"
                block
                class="justify-start"
              />
            </BoardForm>
          </li>
        </ul>
      </template>
    </UCollapsible>
  </nav>
</template>
