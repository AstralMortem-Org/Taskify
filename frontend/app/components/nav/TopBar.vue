<template>
  <UHeader
    title="Taskify"
    :toggle="false"
  >
    <template #left>
      <slot name="left">
        <!-- Or the header shows its title here. -->
        <span />
      </slot>
    </template>
    <NuxtLink
      to="/"
      class="flex items-center gap-3 rounded-md text-2xl font-bold text-white outline-white focus-visible:outline-2 sm:text-3xl"
    >
      <img
        src="/img/logo.svg"
        alt=""
        class="h-10"
      >
      Taskify
    </NuxtLink>
    <template #right>
      <slot name="right">
        <NavLanguages />
        <UColorModeButton
          size="xl"
          class="text-white hover:text-default"
        />
      </slot>
    </template>
  </UHeader>
</template>
