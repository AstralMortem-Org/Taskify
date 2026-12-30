<script setup lang="ts">
const menuOpen = ref(false)
const route = useRoute()
useLive()
watch(() => route.path, () => {
  menuOpen.value = false
})
</script>

<template>
  <div class="flex min-h-screen flex-col bg-page">
    <NavTopBar>
      <template #left>
        <USlideover
          v-model:open="menuOpen"
          side="left"
          :title="t('nav.menu')"
        >
          <UButton
            icon="i-lucide-menu"
            color="neutral"
            variant="ghost"
            size="xl"
            :aria-label="t('nav.openMenu')"
            class="lg:hidden"
          />
          <template #body>
            <NavBoards />
          </template>
        </USlideover>
      </template>
      <template #right>
        <NavSearch />
        <NavTimers />
        <NavNotifications />
      </template>
    </NavTopBar>
    <div class="flex w-full flex-1 items-start gap-4 p-3 sm:p-4">
      <UCard class="sticky top-20 hidden max-h-[calc(100dvh-6rem)] w-64 shrink-0 overflow-y-auto lg:block">
        <NavBoards />
      </UCard>
      <main class="min-w-0 flex-1">
        <slot />
      </main>
    </div>
  </div>
</template>
