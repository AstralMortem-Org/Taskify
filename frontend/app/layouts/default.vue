<script setup lang="ts">
useLive()
// The group is made to grow with the page: the window scrolls, so the router keeps the position.
</script>

<template>
  <UDashboardGroup
    unit="rem"
    class="relative inset-auto min-h-svh overflow-visible"
  >
    <UDashboardSidebar
      id="main"
      collapsible
      :default-size="16"
      class="sticky top-0 h-svh min-w-0 bg-page data-[collapsed=true]:invisible data-[collapsed=true]:border-0"
      :ui="{ header: 'h-14', body: 'px-3', footer: 'border-t border-default px-3' }"
    >
      <template #header>
        <NavLogo />
      </template>
      <NavBoards />
      <template #footer>
        <NavUser />
      </template>
    </UDashboardSidebar>
    <div class="flex min-w-0 flex-1 flex-col">
      <header class="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-1.5 border-b border-default bg-default px-3 sm:px-6">
        <UDashboardSidebarToggle />
        <UDashboardSidebarCollapse />
        <NavSearch />
        <div class="ml-auto flex items-center gap-1.5">
          <NavTimers />
          <NavNotifications />
        </div>
      </header>
      <main class="min-w-0 flex-1 p-4 sm:p-6">
        <slot />
      </main>
    </div>
  </UDashboardGroup>
</template>
