<script setup lang="ts">
import type { ApiToken, ApiTokenAccess, NewApiToken } from '~/types/api'

const api = useApi()
const attempt = useErrorToast()
const keys = ref<ApiToken[]>()
const made = ref<NewApiToken>()
const now = Date.now()

const accesses: { value: ApiTokenAccess, label: string }[] = [
  { value: 'read', label: 'Read only' },
  { value: 'full', label: 'Read and change' }
]
const lifetimes = [
  { value: 30, label: 'Expires in 30 days' },
  { value: 90, label: 'Expires in 90 days' },
  { value: 365, label: 'Expires in a year' },
  { value: 0, label: 'Never expires' }
]
const state = reactive({ name: '', access: 'full' as ApiTokenAccess, days: 90 })

onMounted(() => attempt(async () => {
  keys.value = await api<ApiToken[]>('/auth/me/tokens')
}))

function add() {
  return attempt(async () => {
    made.value = await api<NewApiToken>('/auth/me/tokens', {
      method: 'POST',
      body: { name: state.name, access: state.access, expires_in_days: state.days || null }
    })
    keys.value?.push(made.value)
    state.name = ''
  })
}

function toggle(key: ApiToken, is_enabled: boolean) {
  return attempt(async () => {
    Object.assign(key, await api<ApiToken>(`/auth/me/tokens/${key.id}`, { method: 'PATCH', body: { is_enabled } }))
  })
}

async function remove(key: ApiToken) {
  await api(`/auth/me/tokens/${key.id}`, { method: 'DELETE' })
  keys.value = keys.value?.filter(item => item.id !== key.id)
  if (made.value?.id === key.id) made.value = undefined
}

function isExpired(key: ApiToken) {
  return !!key.expires_at && Date.parse(key.expires_at) <= now
}

function describe(key: ApiToken) {
  const ends = key.expires_at && `${isExpired(key) ? 'expired' : 'expires'} ${formatMoment(key.expires_at)}`
  return [
    accesses.find(item => item.value === key.access)!.label,
    ends || 'never expires',
    key.last_used_at ? `last used ${formatMoment(key.last_used_at)}` : 'never used'
  ].join(', ')
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <p class="text-sm text-muted">
      A key lets a script or an assistant work with your boards as you. It cannot change your account.
      Send it as <code>Authorization: Bearer</code>.
    </p>
    <CopyField
      v-if="made"
      :label="`Key ${made.name}`"
      :value="made.token"
      help="Copy it now: it is not shown again."
    />
    <ul class="flex flex-col gap-3">
      <li
        v-for="key in keys"
        :key="key.id"
        class="flex items-center gap-3"
      >
        <span class="flex min-w-0 flex-1 flex-col">
          <span class="truncate">{{ key.name }}</span>
          <span
            class="text-sm"
            :class="isExpired(key) ? 'text-error' : 'text-muted'"
          >{{ describe(key) }}</span>
        </span>
        <USwitch
          :model-value="key.is_enabled && !isExpired(key)"
          :disabled="isExpired(key)"
          :aria-label="`${key.name} is enabled`"
          @update:model-value="value => toggle(key, value)"
        />
        <DeleteModal
          kind="API key"
          :name="key.name"
          note="What uses it stops working."
          :action="() => remove(key)"
        >
          <UButton
            icon="i-lucide-trash-2"
            color="error"
            variant="ghost"
            :aria-label="`Delete ${key.name}`"
          />
        </DeleteModal>
      </li>
    </ul>
    <form
      class="flex flex-wrap gap-2"
      @submit.prevent="add"
    >
      <UInput
        v-model="state.name"
        placeholder="What is it for?"
        aria-label="Name of the new key"
        maxlength="255"
        class="w-full"
      />
      <USelect
        v-model="state.access"
        :items="accesses"
        aria-label="What the key may do"
        class="min-w-40 flex-1"
      />
      <USelect
        v-model="state.days"
        :items="lifetimes"
        aria-label="When the key expires"
        class="min-w-40 flex-1"
      />
      <UButton
        type="submit"
        label="Create key"
        :disabled="!state.name.trim()"
      />
    </form>
  </div>
</template>
