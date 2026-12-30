<template>
  <div class="flex min-h-screen flex-col bg-elevated">
    <NavTopBar />
    <main class="mx-auto w-full flex-1 p-4 md:max-w-[90vw] xl:max-w-[80vw]">
      <slot />
    </main>
  </div>
</template>
