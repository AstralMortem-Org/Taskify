<script setup lang="ts">
import type { Burndown, CardCycle, SprintVelocity } from '~/types/api'

const api = useApi()
const { board } = useBoard()
const attempt = useErrorToast()

const velocity = ref<SprintVelocity[] | null>(null)
const burndown = ref<Burndown | null>(null)
const cycles = ref<CardCycle[] | null>(null)
const days = ref(90)
const chosen = ref<string>()
const unitChoice = ref<'points' | 'cards'>()

const sprints = computed(() => [
  ...board.value?.sprints.filter(sprint => sprint.status === 'active') ?? [],
  ...velocity.value?.map(item => item.sprint).reverse() ?? []
])
const sprintId = computed(() => sprints.value.find(sprint => sprint.id === chosen.value)?.id ?? sprints.value[0]?.id)
const hasPoints = computed(() => !!burndown.value?.points.some(point => point.points) || !!velocity.value?.some(item => item.at_start.points || item.at_end.points))
const unit = computed(() => unitChoice.value ?? (hasPoints.value ? 'points' : 'cards'))

const sprint = computed(() => sprints.value.find(sprint => sprint.id === sprintId.value))
const progress = computed(() => {
  const now = burndown.value?.points.at(-1)
  if (!now || !sprint.value) return null
  const [done, all] = unit.value === 'points' ? [now.done_points, now.points] : [now.done_cards, now.cards]
  const behind = sprint.value.status === 'active' ? behindPace(burndown.value!, unit.value, Date.now()) : null
  return { name: sprint.value.name, done, all, behind }
})
const pace = computed(() => {
  const behind = progress.value?.behind
  if (behind == null) return null
  if (!behind) return { icon: 'i-lucide-check', color: 'text-success', text: t('reports.onPace') }
  return behind > 0
    ? { icon: 'i-lucide-trending-down', color: 'text-warning', text: t('reports.behind', { count: behind }) }
    : { icon: 'i-lucide-trending-up', color: 'text-success', text: t('reports.ahead', { count: -behind }) }
})
const times = computed(() => cycles.value?.map(cycleDays) ?? [])

const range = [30, 90, 180, 365].map(value => ({ value, label: t('reports.last', { count: value }) }))
const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone

// Loaded again whenever somebody changes the board.
watch(board, () => attempt(async () => {
  velocity.value = await api<SprintVelocity[]>(`/boards/${board.value!.id}/velocity`)
}), { immediate: true })
watch([board, sprintId], ([, id]) => id && attempt(async () => {
  const loaded = await api<Burndown>(`/sprints/${id}/burndown`, { query: { timezone } })
  if (id === sprintId.value) burndown.value = loaded
}), { immediate: true })
watch([board, days], ([, period]) => attempt(async () => {
  const loaded = await api<CardCycle[]>(`/boards/${board.value!.id}/cycle-time`, { query: { days: period } })
  if (period === days.value) cycles.value = loaded
}), { immediate: true })
</script>

<template>
  <div
    v-if="velocity && cycles"
    class="flex flex-col gap-4 text-default"
  >
    <div class="flex items-center justify-between gap-3">
      <h2 class="text-lg font-semibold">
        {{ t('reports.overview') }}
      </h2>
      <USelect
        :model-value="unit"
        :items="[{ value: 'points', label: t('reports.points') }, { value: 'cards', label: t('reports.cards') }]"
        :aria-label="t('reports.count')"
        class="w-32"
        @update:model-value="value => unitChoice = value as 'points' | 'cards'"
      />
    </div>
    <dl
      v-if="progress || velocity.length || cycles.length"
      class="grid gap-4 sm:grid-cols-3"
    >
      <UCard v-if="progress">
        <dt class="truncate text-sm text-muted">
          {{ t('reports.doneIn', { name: progress.name }) }}
        </dt>
        <dd>
          <p class="mt-1 text-3xl font-semibold tracking-tight">
            {{ progress.done }} <span class="text-base font-normal tracking-normal text-muted">{{ t(`reports.of.${unit}`, { all: progress.all }) }}</span>
          </p>
          <UProgress
            :model-value="progress.done"
            :max="progress.all || 1"
            size="sm"
            class="my-2"
            :aria-label="t('common.progress')"
          />
          <p
            v-if="pace"
            class="flex items-center gap-1.5 text-sm"
          >
            <UIcon
              :name="pace.icon"
              class="size-4 shrink-0"
              :class="pace.color"
            />
            {{ pace.text }}
          </p>
        </dd>
      </UCard>
      <UCard v-if="velocity.length">
        <dt class="text-sm text-muted">
          {{ t('reports.average') }}
        </dt>
        <dd>
          <p class="mt-1 text-3xl font-semibold tracking-tight">
            {{ averageCompleted(velocity, unit) }} <span class="text-base font-normal tracking-normal text-muted">{{ t(`reports.unit.${unit}`) }}</span>
          </p>
          <p class="mt-2 text-sm text-muted">
            {{ t('reports.completedSprints', { count: velocity.length }) }}
          </p>
        </dd>
      </UCard>
      <UCard v-if="times.length">
        <dt class="text-sm text-muted">
          {{ t('reports.cycleTime') }}
        </dt>
        <dd>
          <p class="mt-1 text-3xl font-semibold tracking-tight">
            {{ formatDays(percentile(times, 0.5)) }}
          </p>
          <p class="mt-2 text-sm text-muted">
            {{ t('reports.cycleText', { time: formatDays(percentile(times, 0.85)) }) }}
          </p>
        </dd>
      </UCard>
    </dl>
    <UCard>
      <div class="mb-4 flex flex-wrap items-center gap-3">
        <h2 class="mr-auto text-lg font-semibold">
          {{ t('reports.burndown') }}
        </h2>
        <USelect
          v-if="sprintId"
          :model-value="sprintId"
          :items="sprints.map(sprint => ({ value: sprint.id, label: sprint.name }))"
          :aria-label="t('reports.sprint')"
          class="w-48"
          @update:model-value="id => chosen = id"
        />
      </div>
      <ChartBurndown
        v-if="sprintId && burndown"
        :data="burndown"
        :unit="unit"
      />
      <UEmpty
        v-else-if="!sprintId"
        variant="naked"
        icon="i-lucide-trending-down"
        :description="t('reports.noSprint')"
      />
    </UCard>
    <div class="grid items-start gap-4 xl:grid-cols-2">
      <UCard class="min-w-0">
        <h2 class="mb-4 flex min-h-8 items-center text-lg font-semibold">
          {{ t('reports.velocity') }}
        </h2>
        <ChartVelocity
          v-if="velocity.length"
          :data="velocity"
          :unit="unit"
        />
        <UEmpty
          v-else
          variant="naked"
          icon="i-lucide-chart-column"
          :description="t('reports.noVelocity')"
        />
      </UCard>
      <UCard class="min-w-0">
        <div class="mb-4 flex flex-wrap items-center gap-3">
          <h2 class="mr-auto text-lg font-semibold">
            {{ t('reports.cycleTime') }}
          </h2>
          <USelect
            v-model="days"
            :items="range"
            :aria-label="t('reports.period')"
            class="w-40"
          />
        </div>
        <ChartCycleTime
          v-if="cycles.length"
          :data="cycles"
          :days="days"
          :board-key="board!.key"
        />
        <UEmpty
          v-else
          variant="naked"
          icon="i-lucide-timer"
          :description="t('reports.noCycles')"
        />
      </UCard>
    </div>
  </div>
  <USkeleton
    v-else
    class="h-64"
  />
</template>
