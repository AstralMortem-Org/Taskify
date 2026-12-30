<script setup lang="ts">
const { verb = 'Delete', action } = defineProps<{ kind: string, name: string, verb?: string, note?: string, action: () => Promise<unknown> }>()
const open = defineModel<boolean>('open', { default: false })
const attempt = useErrorToast()

async function confirm() {
  if (await attempt(action)) open.value = false
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="`${verb} ${kind}`"
    :ui="{ footer: 'justify-end' }"
  >
    <slot />
    <template #body>
      <p>
        Are you sure you want to {{ verb.toLowerCase() }} <strong class="wrap-anywhere">{{ name }}</strong>?
        <template v-if="verb === 'Delete'">
          This cannot be undone.
        </template>
      </p>
      <p
        v-if="note"
        class="mt-2"
      >
        {{ note }}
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
        :label="verb"
        color="error"
        loading-auto
        @click="confirm"
      />
    </template>
  </UModal>
</template>
