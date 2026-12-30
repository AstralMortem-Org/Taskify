<template>
  <div class="relative flex min-h-screen flex-col overflow-hidden bg-page">
    <img
      src="/img/left_banner.svg"
      alt=""
      class="absolute top-1/5 left-[-12%] hidden md:block dark:opacity-50"
    >
    <img
      src="/img/right_banner.svg"
      alt=""
      class="absolute top-1/5 right-[-12%] hidden md:block dark:opacity-50"
    >
    <NavTopBar />
    <main class="relative flex justify-center px-4 py-8">
      <UCard class="w-full max-w-sm">
        <div class="flex flex-col gap-5 p-4">
          <img
            src="/img/logo_primary.svg"
            alt=""
            class="mx-auto size-14"
          >
          <slot />
        </div>
      </UCard>
    </main>
  </div>
</template>
