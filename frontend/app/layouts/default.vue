<script setup lang="ts">
const menuOpen = ref(false)
const route = useRoute()
useLive()
watch(() => route.path, () => {
  menuOpen.value = false
})
</script>

<template>
  <div class="flex min-h-screen flex-col bg-elevated">
    <NavTopBar>
      <USlideover
        v-model:open="menuOpen"
        side="left"
        title="Menu"
      >
        <UButton
          icon="i-lucide-menu"
          color="neutral"
          variant="ghost"
          size="xl"
          aria-label="Open menu"
          class="absolute inset-y-0 left-3 my-auto h-fit md:hidden"
        />
        <template #body>
          <NavBoards />
        </template>
      </USlideover>
      <div class="absolute inset-y-0 right-3 my-auto flex h-fit gap-1">
        <NavSearch />
        <NavNotifications />
      </div>
    </NavTopBar>
    <div class="mx-auto flex w-full flex-1 items-start gap-4 p-4 md:max-w-[90vw] xl:max-w-[80vw]">
      <UCard class="hidden w-[30%] max-w-xs shrink-0 rounded-4xl md:block">
        <NavBoards />
      </UCard>
      <main class="min-w-0 flex-1">
        <slot />
      </main>
    </div>
  </div>
</template>
