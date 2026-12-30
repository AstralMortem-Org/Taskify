<script setup lang="ts">
const props = defineProps<{ kind: string, name: string, action: () => Promise<unknown> }>()
const open = defineModel<boolean>('open', { default: false })
const attempt = useErrorToast()

async function confirm() {
  if (await attempt(props.action)) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="`Delete ${kind}`"
    :ui="{ footer: 'justify-end' }"
  >
    <slot />
    <template #body>
      <p>
        Are you sure you want to delete <strong class="wrap-anywhere">{{ name }}</strong>? This cannot be undone.
      </p>
    </template>
    <template #footer>
      <UButton
        label="Cancel"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        label="Delete"
        color="error"
        loading-auto
        @click="confirm"
      />
    </template>
  </UModal>
</template>
