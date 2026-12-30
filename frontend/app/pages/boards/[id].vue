<script setup lang="ts">
definePageMeta({ middleware: 'auth', alias: '/boards/member/:id' })

const route = useRoute()
const { board, canEdit, load } = useBoard()
const error = ref('')
useSeoMeta({ title: () => board.value?.title ?? t('board.one') })

// Gone while it was open: deleted, or no longer shared.
watch(board, (now, before) => {
  if (before && !now) error.value = t('board.notFound')
})

onMounted(async () => {
  try {
    await load(route.params.id as string)
  } catch (err) {
    error.value = apiErrorMessage(err)
  }
})
</script>

<template>
  <BoardView
    v-if="board && board.id === route.params.id"
    :board="board"
    :readonly="!canEdit"
  />
  <BoardUnavailable
    v-else
    :error="error"
  />
</template>
