<script setup lang="ts">
import type { OAuthAccount } from '~/types/api'

const { user } = useAuth()
const api = useApi()

async function unlink(account: OAuthAccount) {
  await api(`/auth/oauth/accounts/${account.id}`, { method: 'DELETE' })
  user.value!.oauth_accounts = user.value!.oauth_accounts.filter(item => item.id !== account.id)
}
</script>

<template>
  <div>
    <ul class="flex flex-col gap-3">
      <li
        v-for="account in user?.oauth_accounts"
        :key="account.id"
        class="flex items-center gap-3"
      >
        <UIcon
          :name="oauthProviders[account.provider].icon"
          class="size-6"
        />
        <span class="min-w-0 flex-1">
          {{ oauthProviders[account.provider].label }}
          <span class="block truncate text-sm text-muted">{{ account.account_email }}</span>
        </span>
        <DeleteModal
          :title="t('profile.disconnectAccount')"
          question="confirm.disconnect"
          :confirm="t('profile.disconnect')"
          :name="account.account_email"
          :action="() => unlink(account)"
        >
          <UButton
            :label="t('profile.disconnect')"
            color="error"
            variant="ghost"
          />
        </DeleteModal>
      </li>
    </ul>
    <p
      v-if="!user?.oauth_accounts.length"
      class="text-sm text-muted"
    >
      {{ t('profile.noAccounts', { email: user?.email ?? '' }) }}
    </p>
  </div>
</template>
