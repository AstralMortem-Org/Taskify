<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Boards' })

const groups = useBoardGroups()
</script>

<template>
  <UCard class="rounded-4xl">
    <h1 class="sr-only">
      Boards
    </h1>
    <div
      v-if="!groups"
      class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      aria-label="Loading boards"
      aria-busy="true"
    >
      <USkeleton
        v-for="i in 3"
        :key="i"
        class="h-15 rounded-2xl"
      />
    </div>
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <section
        v-for="group in groups"
        :key="group.workspace?.id ?? group.name"
        class="flex flex-col gap-4"
      >
        <h2 class="border-b border-default pb-4 text-2xl font-bold wrap-anywhere">
          {{ group.name }}
        </h2>
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <NuxtLink
            v-for="board in group.boards"
            :key="board.id"
            :to="`/boards/${board.id}`"
            class="truncate rounded-2xl bg-primary/5 p-4 text-center text-lg font-bold outline-primary hover:bg-primary/10 focus-visible:outline-2"
            :style="tint(board.background, 0.6)"
          >
            {{ board.title }}
          </NuxtLink>
        </div>
        <UEmpty
          v-if="!group.boards.length"
          variant="naked"
          title="No boards yet"
          :description="group.canCreate ? 'Create the first board to start organizing tasks.' : 'Boards open to this workspace appear here.'"
        >
          <template
            v-if="group.canCreate"
            #actions
          >
            <BoardForm :workspace-id="group.workspace?.id">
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
