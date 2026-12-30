<script setup lang="ts">
import type { Integrations } from '~/types/api'

const { board } = useBoard()
const api = useApi()
const attempt = useErrorToast()
const integrations = ref<Integrations>()

onMounted(() => attempt(async () => {
  integrations.value = await api<Integrations>(`/boards/${board.value!.id}/integrations`)
}))
</script>

<template>
  <USkeleton
    v-if="!integrations"
    class="h-64"
  />
  <div
    v-else
    class="flex max-w-5xl flex-col gap-4"
  >
    <UCard>
      <h2 class="mb-3 text-lg font-semibold">
        {{ t('automation.rules') }}
      </h2>
      <BoardRules v-model="integrations.automations" />
    </UCard>
    <div class="grid items-start gap-4 lg:grid-cols-2">
      <UCard>
        <h2 class="mb-1 text-lg font-semibold">
          GitHub
        </h2>
        <BoardGitHub v-model="integrations.github" />
      </UCard>
      <UCard>
        <h2 class="mb-1 text-lg font-semibold">
          {{ t('automation.webhooks') }}
        </h2>
        <BoardWebhooks v-model="integrations.webhooks" />
      </UCard>
    </div>
    <UAlert
      icon="i-lucide-sparkles"
      color="secondary"
      variant="subtle"
      :title="t('automation.aiTitle')"
      :description="t('automation.aiText')"
      :actions="[{ label: t('automation.aiAction'), to: '/automation', color: 'secondary', variant: 'solid' }]"
      orientation="horizontal"
    />
  </div>
</template>
