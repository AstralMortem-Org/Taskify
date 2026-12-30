<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import type { ListedBoard } from '~/types/api'

const props = defineProps<{ board: ListedBoard }>()
const { remove } = useBoards()
const route = useRoute()
const editing = ref(false)
const deleting = ref(false)

const items = computed<DropdownMenuItem[]>(() => [
  { label: t('common.edit'), icon: 'i-lucide-pencil', onSelect: () => {
    editing.value = true
  } },
  ...(props.board.right === 'manage'
    ? [{ label: t('common.delete'), icon: 'i-lucide-trash-2', color: 'error' as const, onSelect: () => {
        deleting.value = true
      } }]
    : [])
])

async function removeBoard() {
  await remove(props.board.id)
  if (route.params.id === props.board.id) await navigateTo('/')
}
</script>

<template>
  <div>
    <UDropdownMenu
      v-if="board.right !== 'view'"
      :items="items"
    >
      <UButton
        icon="i-lucide-ellipsis"
        color="neutral"
        variant="ghost"
        :aria-label="t('common.actionsFor', { name: board.title })"
      />
    </UDropdownMenu>
    <BoardForm
      v-model:open="editing"
      :board="board"
    />
    <DeleteModal
      v-model:open="deleting"
      :title="t('board.delete')"
      :name="board.title"
      :action="removeBoard"
    />
  </div>
</template>
