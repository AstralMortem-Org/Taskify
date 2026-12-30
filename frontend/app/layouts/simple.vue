<template>
  <div class="flex min-h-screen flex-col bg-elevated">
    <NavTopBar />
    <main class="w-full flex-1 p-3 sm:p-4">
      <slot />
    </main>
  </div>
</template>
