<script setup lang="ts">
const { board, archive, canEdit, canManage, loadArchive, restoreCard, removeArchived } = useBoard()
const attempt = useErrorToast()
const open = ref(false)
const loaded = ref(false)

watch(open, async (isOpen) => {
  if (isOpen) loaded.value = await attempt(loadArchive)
})
</script>

<template>
  <UModal
    v-if="board"
    v-model:open="open"
    title="Archived cards"
  >
    <UButton
      icon="i-lucide-archive"
      color="neutral"
      variant="link"
      class="text-inherit"
      aria-label="Archived cards"
    />
    <template #body>
      <USkeleton
        v-if="!loaded"
        class="h-16"
      />
      <ul
        v-else-if="archive.length"
        class="flex flex-col gap-2"
      >
        <li
          v-for="card in archive"
          :key="card.id"
          class="flex items-center gap-2"
        >
          <ULink
            :to="{ query: { card: card.number } }"
            class="min-w-0 flex-1 truncate font-medium text-default hover:text-primary"
            @click="open = false"
          >
            <span class="text-muted">{{ board.key }}-{{ card.number }}</span> {{ card.title }}
          </ULink>
          <UButton
            v-if="canEdit"
            label="Restore"
            variant="soft"
            size="sm"
            loading-auto
            :aria-label="`Restore ${card.title}`"
            @click="() => attempt(() => restoreCard(card))"
          />
          <DeleteModal
            v-if="canManage"
            kind="card"
            :name="card.title"
            :action="() => removeArchived(card)"
          >
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              size="sm"
              :aria-label="`Delete ${card.title}`"
            />
          </DeleteModal>
        </li>
      </ul>
      <p
        v-else
        class="text-sm text-muted"
      >
        Nothing is archived. Archive a card to take it off the board without deleting it.
      </p>
    </template>
  </UModal>
</template>
