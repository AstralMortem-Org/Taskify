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
  if (!webhook.last_sent_at) return 'Nothing sent yet'
  const when = formatMoment(webhook.last_sent_at)
  return webhook.last_error ? `Failed ${when}: ${webhook.last_error}` : `Delivered ${when}`
}
</script>

<template>
  <div class="flex flex-col gap-4 pt-2">
    <p>
      Every change to a card is sent as JSON to these addresses. The header <code>X-Taskify-Signature-256</code> is the
      HMAC of the body with the secret of the webhook.
    </p>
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
            kind="webhook"
            :name="webhook.url"
            :action="() => remove(webhook)"
          >
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              :aria-label="`Delete ${webhook.url}`"
            />
          </DeleteModal>
        </div>
        <CopyField
          v-if="webhook.secret"
          label="Secret"
          :value="webhook.secret"
          help="Copy it now: it is not shown again."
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
        aria-label="Address of the new webhook"
        maxlength="2000"
        required
        class="flex-1"
      />
      <UButton
        type="submit"
        label="Add webhook"
        :disabled="!url.trim()"
      />
    </form>
  </div>
</template>
