<script setup lang="ts">
import type { User } from '~/types/api'

const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const uploading = ref(false)

async function upload(file: File | null) {
  if (!file) return
  const body = new FormData()
  body.append('file', file)
  uploading.value = true
  const saved = await attempt(async () => {
    user.value = await api<User>('/auth/me/avatar', { method: 'PUT', body })
  })
  uploading.value = false
  if (saved) toast.add({ title: t('profile.avatarSaved'), color: 'success' })
}
</script>

<template>
  <div
    v-if="user"
    class="flex items-center gap-4"
  >
    <UserAvatar
      :person="user"
      size="3xl"
    />
    <!-- Holds nothing itself, so that the same file can be picked again. -->
    <UFileUpload
      v-slot="{ open }"
      :model-value="null"
      accept="image/png,image/jpeg,image/gif,image/webp"
      :aria-label="t('profile.avatar')"
      @update:model-value="file => upload(file as File | null)"
    >
      <UButton
        :label="t('profile.changeAvatar')"
        icon="i-lucide-upload"
        color="neutral"
        variant="outline"
        :loading="uploading"
        @click="open()"
      />
      <p class="mt-1 text-xs text-muted">
        {{ t('profile.avatarHelp') }}
      </p>
    </UFileUpload>
  </div>
</template>
