<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import type { ListedBoard } from '~/types/api'

const props = defineProps<{ board: ListedBoard }>()
const { remove } = useBoards()
const route = useRoute()
const editing = ref(false)
const deleting = ref(false)

const items = computed<DropdownMenuItem[]>(() => [
  { label: 'Edit', icon: 'i-lucide-pencil', onSelect: () => {
    editing.value = true
  } },
  ...(props.board.right === 'manage'
    ? [{ label: 'Delete', icon: 'i-lucide-trash-2', color: 'error' as const, onSelect: () => {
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
        variant="ghost"
        :aria-label="`Actions for ${board.title}`"
      />
    </UDropdownMenu>
    <BoardForm
      v-model:open="editing"
      :board="board"
    />
    <DeleteModal
      v-model:open="deleting"
      kind="board"
      :name="board.title"
      :action="removeBoard"
    />
  </div>
</template>
