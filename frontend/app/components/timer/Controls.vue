<script setup lang="ts">
// The timer of one card with everything that can be done to it.
const { cardId } = defineProps<{ cardId: string, name: string }>()
const emit = defineEmits<{ logged: [] }>()
const { timerOf, secondsOf, run, clear } = useTimers()
const attempt = useErrorToast()

const timer = computed(() => timerOf(cardId))
const now = ref(Date.now())
let ticking: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  ticking = setInterval(() => {
    now.value = Date.now()
  }, 1000)
})
onUnmounted(() => clearInterval(ticking))
</script>

<template>
  <div class="flex flex-wrap items-center gap-2">
    <span
      v-if="timer"
      role="timer"
      class="mr-1 text-lg font-semibold tabular-nums"
      :class="timer.is_running ? 'text-primary' : 'text-muted'"
    >{{ formatClock(secondsOf(timer, now)) }}</span>
    <UButton
      v-if="timer?.is_running"
      :label="t('time.stop')"
      icon="i-lucide-square"
      color="neutral"
      variant="outline"
      size="sm"
      loading-auto
      @click="() => attempt(() => run(cardId, false))"
    />
    <UButton
      v-else
      :label="timer ? t('time.resume') : t('time.start')"
      icon="i-lucide-play"
      color="neutral"
      variant="outline"
      size="sm"
      loading-auto
      @click="() => attempt(() => run(cardId, true))"
    />
    <span
      v-if="timer?.is_completed && !timer.is_running"
      class="order-last w-full text-sm text-muted"
    >{{ t('time.cardDone') }}</span>
    <TimerLogWork
      :card-id="cardId"
      :name="name"
      @logged="emit('logged')"
    />
    <DeleteModal
      v-if="timer"
      :title="t('time.clear')"
      :name="name"
      question="confirm.clearTimer"
      :confirm="t('common.clear')"
      :action="() => clear(cardId)"
    >
      <UButton
        :label="t('common.clear')"
        color="neutral"
        variant="ghost"
        size="sm"
      />
    </DeleteModal>
  </div>
</template>
