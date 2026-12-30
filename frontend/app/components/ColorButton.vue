<script setup lang="ts">
// Tells of the new colour once the picker closes, not of every shade on the way there.
const color = defineModel<string>({ required: true })
defineProps<{ label?: string }>()
const draft = ref('')

function onOpen(isOpen: boolean) {
  if (isOpen) draft.value = color.value
  else if (draft.value !== color.value) color.value = draft.value
}
</script>

<template>
  <UPopover @update:open="onOpen">
    <UButton
      :label="label"
      color="neutral"
      variant="outline"
    >
      <template #leading>
        <span
          :style="{ backgroundColor: color || 'white' }"
          class="size-4 rounded-full ring ring-accented"
        />
      </template>
    </UButton>
    <template #content>
      <UColorPicker
        v-model="draft"
        class="p-2"
      />
    </template>
  </UPopover>
</template>
