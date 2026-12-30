<script setup lang="ts">
// A one-line title input: Enter or leaving it saves, Escape cancels.
const props = defineProps<{ label: string, initial?: string, save: (title: string) => Promise<unknown> }>()
const emit = defineEmits<{ close: [] }>()
const attempt = useErrorToast()
const title = ref(props.initial ?? '')
let busy = false // stays true once closing: the input blurs while it is being removed

async function submit() {
  if (busy) return
  busy = true
  const value = title.value.trim()
  if (!value || value === props.initial || await attempt(() => props.save(value))) emit('close')
  else busy = false
}

function cancel() {
  busy = true
  emit('close')
}
</script>

<template>
  <UInput
    v-model="title"
    :placeholder="label"
    :aria-label="label"
    maxlength="255"
    autofocus
    class="w-full"
    @blur="submit"
    @keydown.enter.prevent="submit"
    @keydown.esc.stop="cancel"
  />
</template>
