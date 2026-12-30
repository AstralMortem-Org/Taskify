<script setup lang="ts">
const points = [
  { icon: 'i-lucide-square-kanban', title: t('intro.plan'), text: t('intro.planText') },
  { icon: 'i-lucide-workflow', title: t('intro.rules'), text: t('intro.rulesText') },
  { icon: 'i-lucide-sparkles', title: t('intro.ai'), text: t('intro.aiText') }
]
</script>

<template>
  <div class="flex min-h-screen flex-col bg-page">
    <NavTopBar />
    <div class="grid flex-1 lg:grid-cols-2">
      <main class="flex items-start justify-center px-4 py-8 lg:items-center">
        <UCard class="w-full max-w-md">
          <div class="flex flex-col gap-5 sm:p-3">
            <slot />
          </div>
        </UCard>
      </main>
      <aside
        :aria-label="t('intro.about')"
        class="hidden flex-col justify-center gap-10 border-l border-default bg-default px-12 py-8 lg:flex xl:px-20"
      >
        <p class="max-w-lg text-4xl font-semibold tracking-tight text-balance text-highlighted">
          {{ t('intro.title') }}
        </p>
        <ul class="flex max-w-lg flex-col gap-7">
          <li
            v-for="point in points"
            :key="point.icon"
            class="flex gap-4"
          >
            <UIcon
              :name="point.icon"
              class="mt-0.5 size-6 shrink-0 text-primary"
            />
            <div>
              <p class="font-semibold text-highlighted">
                {{ point.title }}
              </p>
              <p class="text-muted">
                {{ point.text }}
              </p>
            </div>
          </li>
        </ul>
      </aside>
    </div>
  </div>
</template>
