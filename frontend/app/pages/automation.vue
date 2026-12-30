<script setup lang="ts">
import type { NewApiToken, User } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('ai.title') })

const { user } = useAuth()
const { boards } = useBoards()
const api = useApi()
const attempt = useErrorToast()

const made = ref<NewApiToken>()
const address = apiAddress('/mcp')
const command = computed(() => `claude mcp add --transport http taskify ${address} --header "Authorization: Bearer ${made.value?.token ?? 'YOUR_KEY'}"`)
const prompts = [
  { icon: 'i-lucide-list-todo', text: t('ai.promptDay') },
  { icon: 'i-lucide-notebook-pen', text: t('ai.promptNotes') },
  { icon: 'i-lucide-chart-line', text: t('ai.promptSprint') },
  { icon: 'i-lucide-octagon-minus', text: t('ai.promptBlocked') }
]
const managed = computed(() => boards.value?.filter(board => board.right === 'manage') ?? [])

function save(mcp_enabled: boolean) {
  return attempt(async () => {
    user.value = await api<User>('/auth/me', { method: 'PATCH', body: { mcp_enabled } })
  })
}
</script>

<template>
  <div class="mx-auto flex max-w-4xl flex-col gap-10">
    <section class="flex flex-col gap-4">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">
          {{ t('ai.title') }}
        </h1>
        <p class="mt-1 max-w-2xl text-muted">
          {{ t('ai.about') }}
        </p>
      </div>
      <UCard v-if="user">
        <USwitch
          :model-value="user.mcp_enabled"
          color="secondary"
          :label="t('profile.mcpSwitch')"
          :description="t('profile.mcpText')"
          @update:model-value="save"
        />
        <ol
          v-if="user.mcp_enabled"
          class="mt-6 flex flex-col gap-6 border-t border-default pt-6"
        >
          <li>
            <h2 class="mb-2 font-semibold">
              {{ t('ai.stepKey') }}
            </h2>
            <ProfileApiKeys v-model:made="made" />
          </li>
          <li class="flex flex-col gap-4 border-t border-default pt-6">
            <h2 class="font-semibold">
              {{ t('ai.stepConnect') }}
            </h2>
            <CopyField
              :label="t('profile.mcpAddress')"
              :value="address"
            />
            <CopyField
              :label="t('profile.mcpCommand')"
              :value="command"
              :help="made ? t('ai.keyIncluded') : t('profile.mcpHelp')"
            />
          </li>
        </ol>
      </UCard>
      <h2 class="mt-2 font-semibold">
        {{ t('ai.prompts') }}
      </h2>
      <ul class="grid gap-3 sm:grid-cols-2">
        <li
          v-for="prompt in prompts"
          :key="prompt.icon"
          class="flex gap-3 rounded-lg p-3 text-sm ring ring-default"
        >
          <UIcon
            :name="prompt.icon"
            class="mt-0.5 size-4 shrink-0 text-secondary"
          />
          {{ prompt.text }}
        </li>
      </ul>
    </section>

    <section class="flex flex-col gap-4">
      <div>
        <h2 class="text-xl font-semibold tracking-tight">
          {{ t('ai.boards') }}
        </h2>
        <p class="mt-1 max-w-2xl text-muted">
          {{ t('ai.boardsText') }}
        </p>
      </div>
      <ul
        v-if="managed.length"
        class="grid gap-3 sm:grid-cols-2"
      >
        <li
          v-for="board in managed"
          :key="board.id"
        >
          <UButton
            :label="board.title"
            :to="`/boards/${board.id}?view=automation`"
            icon="i-lucide-workflow"
            trailing-icon="i-lucide-arrow-right"
            color="neutral"
            variant="outline"
            size="lg"
            block
            :ui="{ label: 'flex-1 truncate text-left', leadingIcon: 'text-secondary' }"
          />
        </li>
      </ul>
      <p
        v-else-if="boards"
        class="text-sm text-muted"
      >
        {{ t('ai.noBoards') }}
      </p>
    </section>
  </div>
</template>
