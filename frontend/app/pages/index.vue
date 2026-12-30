<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Boards' })

const { boards } = useBoards()
const sections = computed(() => [
  { label: 'My Boards', boards: boards.value?.owned, own: true },
  { label: 'Joined Boards', boards: boards.value?.joined, own: false }
])
</script>

<template>
  <UCard class="rounded-4xl">
    <div class="flex flex-col gap-8">
      <section
        v-for="section in sections"
        :key="section.label"
        class="flex flex-col gap-4"
      >
        <h1 class="border-b border-default pb-4 text-2xl font-bold">
          {{ section.label }}
        </h1>
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <template v-if="!section.boards">
            <USkeleton
              v-for="i in 3"
              :key="i"
              class="h-15 rounded-2xl"
            />
          </template>
          <NuxtLink
            v-for="board in section.boards"
            :key="board.id"
            :to="`/boards/${board.id}`"
            class="truncate rounded-2xl bg-primary/5 p-4 text-center text-lg font-bold outline-primary hover:bg-primary/10 focus-visible:outline-2"
            :style="tint(board.background, 0.6)"
          >
            {{ board.title }}
          </NuxtLink>
        </div>
        <UEmpty
          v-if="section.boards && !section.boards.length"
          variant="naked"
          :title="section.own ? 'No boards yet' : 'Nothing shared with you'"
          :description="section.own ? 'Create your first board to start organizing tasks.' : 'Boards you are added to appear here.'"
        >
          <template
            v-if="section.own"
            #actions
          >
            <BoardForm>
              <UButton
                label="Add board"
                icon="i-lucide-plus"
              />
            </BoardForm>
          </template>
        </UEmpty>
      </section>
    </div>
  </UCard>
</template>
