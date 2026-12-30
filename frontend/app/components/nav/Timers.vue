<script setup lang="ts">
const { timers } = useTimers()
const open = ref(false)
const running = computed(() => timers.value.some(timer => timer.is_running))
</script>

<template>
  <USlideover
    v-if="timers.length || open"
    v-model:open="open"
    :title="t('time.mine')"
  >
    <UChip
      :show="running"
      color="success"
      size="xl"
      inset
    >
      <UButton
        icon="i-lucide-timer"
        color="neutral"
        variant="ghost"
        size="xl"
        class="text-white hover:text-default"
        :aria-label="running ? t('time.mineRunning') : t('time.mine')"
      />
    </UChip>
    <template #body>
      <ul
        v-if="timers.length"
        class="flex flex-col gap-6"
      >
        <li
          v-for="timer in timers"
          :key="timer.card_id"
          class="flex flex-col gap-2"
        >
          <ULink
            :to="`/boards/${timer.board_id}?card=${timer.card_number}`"
            class="font-medium wrap-anywhere text-primary"
            @click="open = false"
          >
            {{ timer.board_key }}-{{ timer.card_number }} {{ timer.card_title }}
          </ULink>
          <TimerControls
            :card-id="timer.card_id"
            :name="`${timer.board_key}-${timer.card_number} ${timer.card_title}`"
          />
        </li>
      </ul>
      <UEmpty
        v-else
        variant="naked"
        icon="i-lucide-timer"
        :title="t('time.none')"
      />
    </template>
  </USlideover>
</template>
