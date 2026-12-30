<script setup lang="ts">
const open = ref(false)
const name = ref('')
const { create } = useWorkspaces()
const attempt = useErrorToast()

async function submit() {
  const done = await attempt(async () => navigateTo(`/workspaces/${(await create(name.value)).id}`))
  if (!done) return
  open.value = false
  name.value = ''
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="t('workspace.add')"
    :description="t('workspace.addText')"
  >
    <UButton
      :label="t('workspace.add')"
      icon="i-lucide-folder-plus"
      color="neutral"
      variant="outline"
      block
    />
    <template #body>
      <UForm
        :state="{ name }"
        class="space-y-4"
        @submit="submit"
      >
        <UFormField
          :label="t('common.name')"
          name="name"
          required
        >
          <UInput
            v-model="name"
            :placeholder="t('workspace.example')"
            maxlength="255"
            pattern=".*\S.*"
            required
            autofocus
            class="w-full"
          />
        </UFormField>
        <div class="flex justify-end gap-2">
          <UButton
            :label="t('common.cancel')"
            color="neutral"
            variant="outline"
            @click="open = false"
          />
          <UButton
            type="submit"
            :label="t('common.create')"
            loading-auto
          />
        </div>
      </UForm>
    </template>
  </UModal>
</template>
