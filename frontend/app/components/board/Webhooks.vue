<script setup lang="ts">
import type { Webhook } from '~/types/api'

const webhooks = defineModel<Webhook[]>({ required: true })
const { board } = useBoard()
const api = useApi()
const attempt = useErrorToast()
const url = ref('')

function add() {
  return attempt(async () => {
    webhooks.value.push(await api<Webhook>(`/boards/${board.value!.id}/webhooks`, { method: 'POST', body: { url: url.value.trim() } }))
    url.value = ''
  })
}

async function remove(webhook: Webhook) {
  await api(`/webhooks/${webhook.id}`, { method: 'DELETE' })
  webhooks.value = webhooks.value.filter(item => item.id !== webhook.id)
}

function describeState(webhook: Webhook) {
  if (!webhook.last_sent_at) return t('webhooks.nothingSent')
  const when = formatMoment(webhook.last_sent_at)
  return webhook.last_error ? t('webhooks.failed', { date: when, error: webhook.last_error }) : t('webhooks.delivered', { date: when })
}
</script>

<template>
  <div class="flex flex-col gap-4 text-sm">
    <i18n-t
      keypath="webhooks.about"
      tag="p"
      scope="global"
    >
      <template #header>
        <code>X-Taskify-Signature-256</code>
      </template>
    </i18n-t>
    <ul class="flex flex-col gap-4">
      <li
        v-for="webhook in webhooks"
        :key="webhook.id"
        class="flex flex-col gap-2"
      >
        <div class="flex items-center gap-2">
          <span class="flex min-w-0 flex-1 flex-col">
            <span
              class="truncate"
              :title="webhook.url"
            >{{ webhook.url }}</span>
            <span
              class="text-sm"
              :class="webhook.last_error ? 'text-error' : 'text-muted'"
            >{{ describeState(webhook) }}</span>
          </span>
          <DeleteModal
            :title="t('webhooks.delete')"
            :name="webhook.url"
            :action="() => remove(webhook)"
          >
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              :aria-label="t('common.deleteOf', { name: webhook.url })"
            />
          </DeleteModal>
        </div>
        <CopyField
          v-if="webhook.secret"
          :label="t('common.secret')"
          :value="webhook.secret"
          :help="t('common.copyNow')"
        />
      </li>
    </ul>
    <form
      class="flex gap-2"
      @submit.prevent="add"
    >
      <UInput
        v-model="url"
        type="url"
        placeholder="https://example.com/hook"
        :aria-label="t('webhooks.address')"
        maxlength="2000"
        required
        class="flex-1"
      />
      <UButton
        type="submit"
        :label="t('webhooks.add')"
        :disabled="!url.trim()"
      />
    </form>
  </div>
</template>
