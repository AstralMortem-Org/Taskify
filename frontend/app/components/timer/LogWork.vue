<script setup lang="ts">
const { cardId } = defineProps<{ cardId: string, name: string }>()
const emit = defineEmits<{ logged: [] }>()
const { timerOf, secondsOf, run, logWork } = useTimers()
const attempt = useErrorToast()
const formId = useId()

const open = ref(false)
const saving = ref(false)
const state = reactive({ day: '', hours: 0, minutes: 0, note: '' })
const total = computed(() => (state.hours ?? 0) * 60 + (state.minutes ?? 0))

// With a timer, starts from what it shows; it stops first, or the form would fall behind.
async function start() {
  if (timerOf(cardId)?.is_running && !await attempt(() => run(cardId, false))) return
  const timer = timerOf(cardId)
  const minutes = timer ? Math.max(1, Math.round(secondsOf(timer) / 60)) : 0
  Object.assign(state, { day: toDay(new Date()), hours: Math.floor(minutes / 60), minutes: minutes % 60, note: '' })
  open.value = true
}

async function submit() {
  if (!total.value || !state.day || saving.value) return
  saving.value = true
  if (await attempt(() => logWork(cardId, state.day, total.value, state.note.trim()))) {
    open.value = false
    emit('logged')
  }
  saving.value = false
}
</script>

<template>
  <UButton
    :label="t('time.log')"
    icon="i-lucide-clipboard-check"
    color="neutral"
    variant="outline"
    size="sm"
    loading-auto
    @click="start"
  />
  <UModal
    v-model:open="open"
    :title="t('time.log')"
    :description="name"
    :ui="{ footer: 'justify-end' }"
  >
    <template #body>
      <UForm
        :id="formId"
        :state="state"
        class="flex flex-col gap-4"
        @submit="submit"
      >
        <div class="grid grid-cols-2 gap-4">
          <UFormField
            :label="t('time.hours')"
            name="hours"
          >
            <UInputNumber
              v-model="state.hours"
              :min="0"
              :max="999"
              class="w-full"
            />
          </UFormField>
          <UFormField
            :label="t('time.minutes')"
            name="minutes"
          >
            <UInputNumber
              v-model="state.minutes"
              :min="0"
              :max="59"
              class="w-full"
            />
          </UFormField>
        </div>
        <UFormField
          :label="t('time.day')"
          name="day"
        >
          <DateField
            v-model="state.day"
            :label="t('time.day')"
          />
        </UFormField>
        <UFormField
          :label="t('time.note')"
          name="note"
        >
          <UTextarea
            v-model="state.note"
            maxlength="1000"
            autoresize
            :rows="2"
            class="w-full"
          />
        </UFormField>
      </UForm>
    </template>
    <template #footer>
      <UButton
        :label="t('common.cancel')"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        type="submit"
        :form="formId"
        :label="t('time.log')"
        :loading="saving"
        :disabled="!total || !state.day"
      />
    </template>
  </UModal>
</template>
