<template>
  <header class="relative flex justify-center bg-linear-to-r from-primary-200 via-primary-500 to-primary-800 py-4">
    <slot />
    <NuxtLink
      to="/"
      class="flex items-center gap-4 rounded-md text-3xl font-bold text-inverted outline-inverted focus-visible:outline-2"
    >
      <img
        src="/img/logo.svg"
        alt=""
      >
      Taskify
    </NuxtLink>
  </header>
</template>
