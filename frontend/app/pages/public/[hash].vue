<script setup lang="ts">
import type { PublicBoard } from '~/types/api'

definePageMeta({ layout: 'simple' })

const route = useRoute()
const api = useApi()
const board = ref<PublicBoard | null>(null)
const error = ref('')
useSeoMeta({ title: () => board.value?.title ?? t('board.public'), robots: 'noindex' })

onMounted(async () => {
  try {
    board.value = await api<PublicBoard>(`/boards/public/${encodeURIComponent(route.params.hash as string)}`)
  } catch (err) {
    error.value = apiErrorMessage(err)
  }
})
</script>

<template>
  <BoardView
    v-if="board"
    :board="board"
    readonly
  />
  <BoardUnavailable
    v-else
    :error="error"
  />
</template>
