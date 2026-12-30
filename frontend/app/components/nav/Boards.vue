<script setup lang="ts">
const { load } = useBoards()
const groups = useBoardGroups()
const attempt = useErrorToast()

const pages = [
  { label: t('nav.home'), icon: 'i-lucide-house', to: '/' },
  { label: t('myWork.title'), icon: 'i-lucide-circle-user', to: '/my-work' },
  { label: t('ai.title'), icon: 'i-lucide-sparkles', to: '/automation' }
]

onMounted(() => attempt(load))
</script>

<template>
  <nav
    :aria-label="t('nav.boards')"
    class="flex flex-col gap-4"
  >
    <ul class="flex flex-col gap-0.5">
      <li
        v-for="page in pages"
        :key="page.to"
      >
        <UButton
          v-bind="page"
          color="neutral"
          variant="ghost"
          active-variant="soft"
          active-color="primary"
          block
          class="justify-start"
        />
      </li>
    </ul>

    <UCollapsible
      v-for="group in groups"
      :key="group.workspace?.id ?? group.name"
      default-open
    >
      <UButton
        :label="group.name"
        color="neutral"
        variant="ghost"
        size="sm"
        block
        trailing-icon="i-lucide-chevron-down"
        class="group font-semibold text-muted"
        :ui="{ label: 'flex-1 truncate text-left', trailingIcon: 'transition-transform group-data-[state=open]:rotate-180' }"
      />
      <template #content>
        <ul class="flex flex-col gap-0.5 pt-1">
          <li
            v-for="board in group.boards"
            :key="board.id"
            class="flex items-center gap-1"
          >
            <UButton
              :label="board.title"
              :to="`/boards/${board.id}`"
              color="neutral"
              variant="ghost"
              active-variant="soft"
              active-color="primary"
              class="min-w-0 flex-1"
              :ui="{ label: 'truncate' }"
            >
              <template #leading>
                <span
                  v-bind="paint(board)"
                  class="size-3 shrink-0 rounded-sm ring ring-accented"
                />
              </template>
            </UButton>
            <BoardActions :board="board" />
          </li>
          <li
            v-if="!group.boards.length"
            class="px-2.5 py-1.5 text-sm text-muted"
          >
            {{ t('nav.noBoards') }}
          </li>
          <li v-if="group.canCreate">
            <BoardForm :workspace-id="group.workspace?.id">
              <UButton
                :label="t('nav.addBoard')"
                icon="i-lucide-plus"
                color="neutral"
                variant="ghost"
                block
                class="justify-start"
              />
            </BoardForm>
          </li>
          <li v-if="group.workspace">
            <UButton
              :label="t('nav.members')"
              :aria-label="t('nav.membersOf', { name: group.name })"
              icon="i-lucide-users"
              color="neutral"
              variant="ghost"
              active-variant="soft"
              active-color="primary"
              block
              class="justify-start"
              :to="`/workspaces/${group.workspace.id}`"
            />
          </li>
          <li v-if="group.workspace">
            <UButton
              :label="t('time.title')"
              :aria-label="t('time.titleOf', { name: group.name })"
              icon="i-lucide-chart-column"
              color="neutral"
              variant="ghost"
              active-variant="soft"
              active-color="primary"
              block
              class="justify-start"
              :to="`/workspaces/${group.workspace.id}/time`"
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
