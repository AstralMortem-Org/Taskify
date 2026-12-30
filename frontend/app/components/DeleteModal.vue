<script setup lang="ts">
// `question` is the key of a message with {name} in it.
const { action, question = 'confirm.delete' } = defineProps<{ title: string, name: string, question?: string, confirm?: string, note?: string, action: () => Promise<unknown> }>()
const open = defineModel<boolean>('open', { default: false })
const attempt = useErrorToast()

async function submit() {
  if (await attempt(action)) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="title"
    :ui="{ footer: 'justify-end' }"
  >
    <slot />
    <template #body>
      <i18n-t
        :keypath="question"
        tag="p"
        scope="global"
      >
        <template #name>
          <strong class="wrap-anywhere">{{ name }}</strong>
        </template>
      </i18n-t>
      <p
        v-if="note"
        class="mt-2"
      >
        {{ note }}
      </p>
    </template>
    <template #footer>
      <UButton
        :label="t('common.cancel')"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        :label="confirm ?? t('common.delete')"
        color="error"
        loading-auto
        @click="submit"
      />
    </template>
  </UModal>
</template>
