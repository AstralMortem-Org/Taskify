<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'

const { user, logout } = useAuth()
const { load } = useBoards()
const groups = useBoardGroups()
const attempt = useErrorToast()

const items: DropdownMenuItem[][] = [
  [{ label: 'Profile', icon: 'i-lucide-user', to: '/auth/profile' }],
  [{ label: 'Log out', icon: 'i-lucide-log-out', color: 'error', onSelect: () => logout() }]
]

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

    <UButton
      label="My work"
      icon="i-lucide-circle-user"
      color="neutral"
      variant="ghost"
      active-variant="soft"
      active-color="primary"
      to="/my-work"
      class="-my-2"
    />

    <UCollapsible
      v-for="group in groups"
      :key="group.workspace?.id ?? group.name"
      default-open
    >
      <template #default="{ open }">
        <button
          type="button"
          class="flex w-full cursor-pointer items-center justify-between gap-2 rounded-md text-left text-xl font-bold outline-primary focus-visible:outline-2"
        >
          <span class="min-w-0 truncate">{{ group.name }}</span>
          <UIcon
            :name="open ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
            class="shrink-0"
          />
        </button>
      </template>
      <template #content>
        <ul class="flex flex-col gap-1 pt-2">
          <li
            v-for="board in group.boards"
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
          <li
            v-if="!group.boards.length"
            class="p-2 text-sm text-muted"
          >
            No boards yet
          </li>
          <li v-if="group.canCreate">
            <BoardForm :workspace-id="group.workspace?.id">
              <UButton
                label="Add board"
                icon="i-lucide-plus"
                variant="ghost"
                block
                class="justify-start"
              />
            </BoardForm>
          </li>
          <li v-if="group.workspace">
            <UButton
              label="Members and settings"
              :aria-label="`Members and settings of ${group.name}`"
              icon="i-lucide-users"
              color="neutral"
              variant="ghost"
              block
              class="justify-start"
              :to="`/workspaces/${group.workspace.id}`"
            />
          </li>
        </ul>
      </template>
    </UCollapsible>
    <USkeleton
      v-if="!groups"
      class="h-24"
    />
    <div
      v-else
      class="flex flex-col gap-2"
    >
      <WorkspaceForm />
      <BoardImport />
    </div>
  </nav>
</template>
