<script setup lang="ts">
const { locale } = useI18n()

useHead({
  meta: [
    { name: 'viewport', content: 'width=device-width, initial-scale=1' }
  ],
  link: [
    { rel: 'icon', href: '/favicon.ico' }
  ],
  htmlAttrs: {
    lang: locale
  },
  titleTemplate: title => title ? `${title} · Taskify` : 'Taskify'
})
</script>

<template>
  <UApp :locale="uiLocales[locale]">
    <!-- Everything is made anew in another language, so texts need not be computed. -->
    <NuxtLayout :key="locale">
      <NuxtPage />
    </NuxtLayout>
  </UApp>
</template>
