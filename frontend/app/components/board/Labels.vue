<script setup lang="ts">
const { board, canManage, addLabel, editLabel, removeLabel } = useBoard()
const attempt = useErrorToast()
const name = ref('')

async function add() {
  const value = name.value.trim()
  if (value && await attempt(() => addLabel({ name: value, color: nextLabelColor(board.value!.labels) }))) name.value = ''
}
</script>

<template>
  <UModal
    v-if="board"
    title="Labels"
  >
    <UButton
      icon="i-lucide-tags"
      color="neutral"
      variant="link"
      class="text-inherit"
      aria-label="Labels"
    />
    <template #body>
      <ul class="flex flex-col gap-2">
        <li
          v-for="label in board.labels"
          :key="label.id"
          class="flex items-center gap-2"
        >
          <input
            type="color"
            :value="label.color"
            :aria-label="`Color of ${label.name}`"
            class="h-8 w-10 shrink-0 cursor-pointer rounded-md outline-primary focus-visible:outline-2"
            @change="(event: Event) => attempt(() => editLabel(label, { name: label.name, color: (event.target as HTMLInputElement).value }))"
          >
          <UInput
            :model-value="label.name"
            :model-modifiers="{ lazy: true }"
            :aria-label="`Name of ${label.name}`"
            maxlength="255"
            class="flex-1"
            @update:model-value="value => String(value).trim() && attempt(() => editLabel(label, { name: String(value), color: label.color }))"
          />
          <DeleteModal
            v-if="canManage"
            kind="label"
            :name="label.name"
            :action="() => removeLabel(label)"
          >
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              :aria-label="`Delete ${label.name}`"
            />
          </DeleteModal>
        </li>
      </ul>
      <form
        class="mt-4 flex gap-2"
        @submit.prevent="add"
      >
        <UInput
          v-model="name"
          placeholder="New label"
          aria-label="New label"
          maxlength="255"
          class="flex-1"
        />
        <UButton
          type="submit"
          label="Add"
          :disabled="!name.trim()"
        />
      </form>
    </template>
  </UModal>
</template>
