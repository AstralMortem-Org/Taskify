<script setup lang="ts">
import type { DateValue } from '@internationalized/date'
import { parseDate, parseDateTime } from '@internationalized/date'

// '2026-12-31', with `time` '2026-12-31T12:00'; '' for no date.
const { label, time, disabled } = defineProps<{ label: string, time?: boolean, disabled?: boolean }>()
const date = defineModel<string>({ required: true })
const open = ref(false)

const value = computed(() => date.value ? (time ? parseDateTime : parseDate)(date.value) : null)

function set(picked: DateValue | null | undefined) {
  date.value = picked?.toString().slice(0, time ? 16 : 10) ?? ''
}

// The calendar knows days alone, so the time already chosen stays.
function pick(picked: DateValue | null | undefined) {
  const day = picked?.toString().slice(0, 10)
  if (day) date.value = time ? `${day}T${date.value.slice(11) || '12:00'}` : day
  open.value = false
}
</script>

<template>
  <UInputDate
    :model-value="value"
    :granularity="time ? 'minute' : 'day'"
    :locale="dateLocale()"
    :aria-label="label"
    :disabled="disabled"
    class="w-full"
    @update:model-value="picked => set(picked as DateValue | null)"
  >
    <template
      v-if="!disabled"
      #trailing
    >
      <UButton
        v-if="date"
        icon="i-lucide-x"
        color="neutral"
        variant="link"
        size="sm"
        class="px-1"
        :aria-label="t('common.clearOf', { name: label })"
        @click="date = ''"
      />
      <UPopover v-model:open="open">
        <UButton
          icon="i-lucide-calendar"
          color="neutral"
          variant="link"
          size="sm"
          class="px-1"
          :aria-label="`${label}: ${t('common.openCalendar')}`"
        />
        <template #content>
          <UCalendar
            :model-value="value"
            class="p-2"
            @update:model-value="picked => pick(picked as DateValue)"
          />
        </template>
      </UPopover>
    </template>
  </UInputDate>
</template>
