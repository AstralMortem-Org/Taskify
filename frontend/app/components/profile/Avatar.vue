<script setup lang="ts">
import type { User } from '~/types/api'

const { user } = useAuth()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const input = useTemplateRef('input')
const uploading = ref(false)

async function upload() {
  const file = input.value?.files?.[0]
  if (!file) return
  const body = new FormData()
  body.append('file', file)
  uploading.value = true
  const saved = await attempt(async () => {
    user.value = await api<User>('/auth/me/avatar', { method: 'PUT', body })
  })
  uploading.value = false
  input.value!.value = '' // lets the same file be picked again
  if (saved) toast.add({ title: 'Avatar updated', color: 'success' })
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
    <div>
      <UButton
        label="Change avatar"
        icon="i-lucide-upload"
        color="neutral"
        variant="outline"
        :loading="uploading"
        @click="input?.click()"
      />
      <p class="mt-1 text-xs text-muted">
        PNG, JPEG, GIF or WebP, up to 5 MB
      </p>
    </div>
    <input
      ref="input"
      type="file"
      accept="image/png,image/jpeg,image/gif,image/webp"
      class="hidden"
      aria-label="Avatar image"
      @change="upload"
    >
  </div>
</template>
