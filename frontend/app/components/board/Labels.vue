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
    :title="t('labels.title')"
  >
    <ToolButton
      :label="t('labels.title')"
      icon="i-lucide-tags"
    />
    <template #body>
      <p
        v-if="!board.labels.length"
        class="text-sm text-muted"
      >
        {{ t('labels.empty') }}
      </p>
      <ul class="flex flex-col gap-2">
        <li
          v-for="label in board.labels"
          :key="label.id"
          class="flex items-center gap-2"
        >
          <ColorButton
            :model-value="label.color"
            :aria-label="t('labels.colorOf', { name: label.name })"
            @update:model-value="color => attempt(() => editLabel(label, { name: label.name, color }))"
          />
          <UInput
            :model-value="label.name"
            :model-modifiers="{ lazy: true }"
            :aria-label="t('labels.nameOf', { name: label.name })"
            maxlength="255"
            class="flex-1"
            @update:model-value="value => String(value).trim() && attempt(() => editLabel(label, { name: String(value), color: label.color }))"
          />
          <DeleteModal
            v-if="canManage"
            :title="t('labels.delete')"
            :name="label.name"
            :action="() => removeLabel(label)"
          >
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              :aria-label="t('common.deleteOf', { name: label.name })"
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
          :placeholder="t('labels.new')"
          :aria-label="t('labels.new')"
          maxlength="255"
          class="flex-1"
        />
        <UButton
          type="submit"
          :label="t('common.add')"
          :disabled="!name.trim()"
        />
      </form>
    </template>
  </UModal>
</template>
