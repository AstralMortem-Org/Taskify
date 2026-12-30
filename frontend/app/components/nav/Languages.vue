<script setup lang="ts">
const languages = useLanguages()
</script>

<template>
  <UDropdownMenu :items="languages">
    <UButton
      icon="i-lucide-languages"
      color="neutral"
      variant="ghost"
      size="xl"
      class="text-inverted hover:text-default"
      :aria-label="t('common.language')"
    />
  </UDropdownMenu>
</template>
