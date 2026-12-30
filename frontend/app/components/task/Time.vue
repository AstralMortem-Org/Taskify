<script setup lang="ts">
import type { Card, Worklog } from '~/types/api'

const { card } = defineProps<{ card: Card, boardKey: string }>()
const { detail, load, removeWorklog } = useCard()
const { canEdit, canManage } = useBoard()
const { user } = useAuth()
const attempt = useErrorToast()
const total = computed(() => detail.value?.worklogs.reduce((sum, item) => sum + item.minutes, 0) ?? 0)

function author(worklog: Worklog) {
  return detail.value?.people.find(person => person.id === worklog.author_id)
}
</script>

<template>
  <section
    v-if="detail && (canEdit || detail.worklogs.length)"
    class="flex flex-col gap-2"
    :aria-label="t('time.title')"
  >
    <h3 class="flex items-center justify-between font-semibold">
      {{ t('time.title') }}
      <span
        v-if="total"
        class="text-sm font-normal text-muted"
      >{{ t('time.total', { time: formatMinutes(total) }) }}</span>
    </h3>
    <TimerControls
      v-if="canEdit"
      :card-id="card.id"
      :name="`${boardKey}-${card.number} ${card.title}`"
      @logged="attempt(() => load(card))"
    />
    <ul
      v-if="detail.worklogs.length"
      class="flex flex-col gap-1 text-sm"
    >
      <li
        v-for="worklog in detail.worklogs.toReversed()"
        :key="worklog.id"
        class="flex items-start gap-3"
      >
        <UserAvatar
          v-if="author(worklog)"
          :person="author(worklog)!"
          size="sm"
        />
        <div class="min-w-0 flex-1">
          <p class="flex flex-wrap items-baseline gap-x-2">
            <strong>{{ formatMinutes(worklog.minutes) }}</strong>
            <span class="text-xs text-muted">{{ author(worklog) ? personName(author(worklog)!) : t('comments.somebody') }}, {{ formatDay(worklog.day, { year: 'numeric' }) }}</span>
          </p>
          <p class="wrap-anywhere whitespace-pre-wrap">
            {{ worklog.note }}
          </p>
        </div>
        <DeleteModal
          v-if="canManage || (canEdit && worklog.author_id === user?.id)"
          :title="t('time.delete')"
          :name="formatMinutes(worklog.minutes)"
          :action="() => removeWorklog(card, worklog)"
        >
          <UButton
            icon="i-lucide-x"
            color="neutral"
            variant="ghost"
            size="sm"
            :aria-label="t('common.deleteOf', { name: formatMinutes(worklog.minutes) })"
          />
        </DeleteModal>
      </li>
    </ul>
  </section>
</template>
