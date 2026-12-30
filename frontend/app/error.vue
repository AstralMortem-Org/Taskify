<script setup lang="ts">
import type { NuxtError } from '#app'

const { error } = defineProps<{ error: NuxtError }>()
const { locale } = useI18n()
const kind = computed(() => error.statusCode === 404 ? '404' : 'other')
</script>

<template>
  <UApp :locale="uiLocales[locale]">
    <div class="flex min-h-screen flex-col bg-elevated">
      <NavTopBar />
      <UError
        :error="{ statusCode: error.statusCode, statusMessage: t(`error.${kind}`), message: t(`error.${kind}Text`) }"
        :clear="{ label: t('common.goHome') }"
      />
    </div>
  </UApp>
</template>
