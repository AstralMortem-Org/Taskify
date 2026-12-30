<script setup lang="ts">
import type { ApiToken, ApiTokenAccess, NewApiToken } from '~/types/api'

const api = useApi()
const attempt = useErrorToast()
const keys = ref<ApiToken[]>()
// The key just created: its secret is shown only now.
const made = defineModel<NewApiToken>('made')
const now = Date.now()

const accesses: { value: ApiTokenAccess, label: string }[] = [
  { value: 'read', label: t('apiKeys.read') },
  { value: 'full', label: t('apiKeys.full') }
]
const lifetimes = [
  { value: 30, label: t('apiKeys.in30') },
  { value: 90, label: t('apiKeys.in90') },
  { value: 365, label: t('apiKeys.in365') },
  { value: 0, label: t('apiKeys.never') }
]
const state = reactive({ name: '', access: 'full' as ApiTokenAccess, days: 90 })

onMounted(() => attempt(async () => {
  keys.value = await api<ApiToken[]>('/auth/me/tokens')
}))

function add() {
  return attempt(async () => {
    const key = await api<NewApiToken>('/auth/me/tokens', {
      method: 'POST',
      body: { name: state.name, access: state.access, expires_in_days: state.days || null }
    })
    made.value = key
    keys.value?.push(key)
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
  const ends = key.expires_at && t(isExpired(key) ? 'apiKeys.expired' : 'apiKeys.expires', { date: formatMoment(key.expires_at) })
  return [
    accesses.find(item => item.value === key.access)!.label,
    ends || t('apiKeys.noExpiry'),
    key.last_used_at ? t('apiKeys.lastUsed', { date: formatMoment(key.last_used_at) }) : t('apiKeys.unused')
  ].join(', ')
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <i18n-t
      keypath="apiKeys.about"
      tag="p"
      scope="global"
      class="text-sm text-muted"
    >
      <template #header>
        <code>Authorization: Bearer</code>
      </template>
    </i18n-t>
    <CopyField
      v-if="made"
      :label="t('apiKeys.made', { name: made.name })"
      :value="made.token"
      :help="t('common.copyNow')"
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
          :aria-label="t('apiKeys.enabled', { name: key.name })"
          @update:model-value="value => toggle(key, value)"
        />
        <DeleteModal
          :title="t('apiKeys.delete')"
          :name="key.name"
          :note="t('apiKeys.deleteNote')"
          :action="() => remove(key)"
        >
          <UButton
            icon="i-lucide-trash-2"
            color="error"
            variant="ghost"
            :aria-label="t('common.deleteOf', { name: key.name })"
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
        :placeholder="t('apiKeys.purpose')"
        :aria-label="t('apiKeys.name')"
        maxlength="255"
        class="w-full"
      />
      <USelect
        v-model="state.access"
        :items="accesses"
        :aria-label="t('apiKeys.access')"
        class="min-w-40 flex-1"
      />
      <USelect
        v-model="state.days"
        :items="lifetimes"
        :aria-label="t('apiKeys.lifetime')"
        class="min-w-40 flex-1"
      />
      <UButton
        type="submit"
        :label="t('apiKeys.create')"
        :disabled="!state.name.trim()"
      />
    </form>
  </div>
</template>
