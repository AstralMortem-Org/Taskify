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

const range = [30, 90, 180, 365].map(value => ({ value, label: `Last ${value} days` }))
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
    <UCard>
      <div class="mb-4 flex flex-wrap items-center gap-3">
        <h2 class="mr-auto text-lg font-bold">
          Burndown
        </h2>
        <USelect
          v-if="sprintId"
          :model-value="sprintId"
          :items="sprints.map(sprint => ({ value: sprint.id, label: sprint.name }))"
          aria-label="Sprint"
          class="w-48"
          @update:model-value="id => chosen = id"
        />
        <USelect
          v-if="sprintId"
          :model-value="unit"
          :items="[{ value: 'points', label: 'Points' }, { value: 'cards', label: 'Cards' }]"
          aria-label="Count"
          class="w-28"
          @update:model-value="value => unitChoice = value as 'points' | 'cards'"
        />
      </div>
      <ChartBurndown
        v-if="sprintId && burndown"
        :data="burndown"
        :unit="unit"
      />
      <p
        v-else-if="!sprintId"
        class="text-sm text-muted"
      >
        Start a sprint in the backlog to see how its work goes down day by day.
      </p>
    </UCard>
    <UCard>
      <h2 class="mb-4 text-lg font-bold">
        Velocity
      </h2>
      <ChartVelocity
        v-if="velocity.length"
        :data="velocity"
        :unit="unit"
      />
      <p
        v-else
        class="text-sm text-muted"
      >
        Complete a sprint to see how much the team gets done in one.
      </p>
    </UCard>
    <UCard>
      <div class="mb-4 flex flex-wrap items-center gap-3">
        <h2 class="mr-auto text-lg font-bold">
          Cycle time
        </h2>
        <USelect
          v-model="days"
          :items="range"
          aria-label="Period"
          class="w-40"
        />
      </div>
      <ChartCycleTime
        v-if="cycles.length"
        :data="cycles"
        :days="days"
        :board-key="board!.key"
      />
      <p
        v-else
        class="text-sm text-muted"
      >
        No cards went from a column where work is in progress to done in this time. Set the stage of each column in its settings.
      </p>
    </UCard>
  </div>
  <USkeleton
    v-else
    class="h-64"
  />
</template>
