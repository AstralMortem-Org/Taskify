<script setup lang="ts">
import type { Integrations } from '~/types/api'

const { board } = useBoard()
const api = useApi()
const attempt = useErrorToast()
const open = ref(false)
const integrations = ref<Integrations>()

const tabs = [
  { label: t('automation.rules'), slot: 'rules' as const },
  { label: 'GitHub', slot: 'github' as const },
  { label: t('automation.webhooks'), slot: 'webhooks' as const }
]

watch(open, async (isOpen) => {
  integrations.value = undefined // secrets go with the dialog
  if (isOpen && !await attempt(async () => {
    integrations.value = await api<Integrations>(`/boards/${board.value!.id}/integrations`)
  })) open.value = false
})
</script>

<template>
  <UModal
    v-model:open="open"
    :title="t('automation.title')"
    :description="t('automation.description')"
    :ui="{ content: 'max-w-2xl' }"
  >
    <ToolButton
      :label="t('automation.title')"
      icon="i-lucide-workflow"
    />
    <template #body>
      <USkeleton
        v-if="!integrations"
        class="h-40"
      />
      <UTabs
        v-else
        :items="tabs"
        variant="link"
        color="neutral"
      >
        <template #rules>
          <BoardRules v-model="integrations.automations" />
        </template>
        <template #github>
          <BoardGitHub v-model="integrations.github" />
        </template>
        <template #webhooks>
          <BoardWebhooks v-model="integrations.webhooks" />
        </template>
      </UTabs>
    </template>
  </UModal>
</template>
