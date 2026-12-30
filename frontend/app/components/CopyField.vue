<script setup lang="ts">
const { label, value } = defineProps<{ label: string, value: string, help?: string }>()
const toast = useToast()
const attempt = useErrorToast()

function copy() {
  return attempt(async () => {
    await navigator.clipboard.writeText(value)
    toast.add({ title: t('common.copied'), color: 'success' })
  })
}
</script>

<template>
  <UFormField
    :label="label"
    :help="help"
  >
    <div class="flex gap-2">
      <UInput
        :model-value="value"
        readonly
        class="flex-1"
        :ui="{ base: 'font-mono' }"
      />
      <UButton
        icon="i-lucide-copy"
        variant="soft"
        :aria-label="t('common.copyOf', { name: label })"
        @click="copy"
      />
    </div>
  </UFormField>
</template>
