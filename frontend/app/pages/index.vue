<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('nav.boards') })

const groups = useBoardGroups()
</script>

<template>
  <UCard>
    <h1 class="sr-only">
      {{ t('nav.boards') }}
    </h1>
    <div
      v-if="!groups"
      class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      :aria-label="t('home.loading')"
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
        <h2 class="border-b border-default pb-4 text-2xl font-bold text-highlighted wrap-anywhere">
          {{ group.name }}
        </h2>
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <!-- The card gives a style to its link alone, so the colour is around it. -->
          <div
            v-for="board in group.boards"
            :key="board.id"
            class="grid rounded-lg bg-primary/5"
            :style="tint(board.background, 0.6)"
          >
            <UPageCard
              :to="`/boards/${board.id}`"
              :title="board.title"
              :description="board.description ?? undefined"
              variant="ghost"
              :ui="{ root: 'outline-primary', container: 'p-4 sm:p-4', title: 'truncate text-inherit', description: 'line-clamp-2 text-inherit opacity-80' }"
            />
          </div>
        </div>
        <UEmpty
          v-if="!group.boards.length"
          variant="naked"
          :title="t('nav.noBoards')"
          :description="group.canCreate ? t('home.createFirst') : t('home.willAppear')"
        >
          <template
            v-if="group.canCreate"
            #actions
          >
            <BoardForm :workspace-id="group.workspace?.id">
              <UButton
                :label="t('nav.addBoard')"
                icon="i-lucide-plus"
              />
            </BoardForm>
          </template>
        </UEmpty>
      </section>
    </div>
  </UCard>
</template>
