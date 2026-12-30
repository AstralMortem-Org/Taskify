<template>
  <div class="flex min-h-screen flex-col bg-default">
    <NavTopBar />
    <main class="w-full flex-1 p-4 sm:p-6">
      <slot />
    </main>
  </div>
</template>
