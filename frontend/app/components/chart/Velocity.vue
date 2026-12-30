<script setup lang="ts">
import type { SprintVelocity } from '~/types/api'

const props = defineProps<{ data: SprintVelocity[], unit: 'points' | 'cards' }>()
const plot = ref({ left: 0, right: 1 })
const hovered = ref<number | null>(null)

const sprints = computed(() => props.data.map(({ sprint, at_start, at_end }) => ({
  id: sprint.id,
  name: sprint.name,
  planned: props.unit === 'points' ? at_start.points : at_start.cards,
  completed: props.unit === 'points' ? at_end.done_points : at_end.done_cards
})))
const average = computed(() => Math.round(sprints.value.reduce((sum, sprint) => sum + sprint.completed, 0) / sprints.value.length * 10) / 10)

const band = computed(() => (plot.value.right - plot.value.left) / sprints.value.length)
const bar = computed(() => Math.min(24, band.value / 2 - 6))
function center(index: number) {
  return plot.value.left + band.value * (index + 0.5)
}
const xTicks = computed(() => sprints.value.map((sprint, index) => {
  const room = Math.max(3, Math.floor(band.value / 7))
  return { x: center(index), label: sprint.name.length > room ? `${sprint.name.slice(0, room - 1)}…` : sprint.name }
}))
const tip = computed(() => {
  const sprint = hovered.value === null ? undefined : sprints.value[hovered.value]
  return sprint && {
    x: center(hovered.value!),
    title: sprint.name,
    rows: [
      { value: String(sprint.planned), label: t('chart.planned'), color: 'var(--color-series-2)' },
      { value: String(sprint.completed), label: t('chart.completed'), color: 'var(--color-series-1)' }
    ]
  }
})

// Rounded at the top, square on the baseline.
function column(x: number, top: number, bottom: number) {
  const radius = Math.min(4, bottom - top)
  return `M${x},${bottom}V${top + radius}Q${x},${top} ${x + radius},${top}H${x + bar.value - radius}Q${x + bar.value},${top} ${x + bar.value},${top + radius}V${bottom}Z`
}
</script>

<template>
  <div class="flex flex-col gap-2">
    <p class="flex gap-4 text-sm">
      <span class="flex items-center gap-1.5"><span class="size-3 rounded-xs bg-series-2" /> {{ t('chart.plannedAtStart') }}</span>
      <span class="flex items-center gap-1.5"><span class="size-3 rounded-xs bg-series-1" /> {{ t('chart.completedLegend') }}</span>
    </p>
    <ChartPlot
      :label="t(`chart.velocityLabel.${unit}`, { average })"
      :max="Math.max(...sprints.flatMap(sprint => [sprint.planned, sprint.completed]))"
      :x-ticks="xTicks"
      :tip="tip"
      @resize="size => plot = size"
      @leave="hovered = null"
    >
      <template #default="{ y, top, bottom, left, right }">
        <g
          v-for="(sprint, index) in sprints"
          :key="sprint.id"
          tabindex="0"
          role="img"
          :aria-label="t('chart.velocityBar', { name: sprint.name, planned: sprint.planned, completed: sprint.completed })"
          class="outline-none"
          @pointerenter="hovered = index"
          @focus="hovered = index"
          @blur="hovered = null"
        >
          <rect
            :x="center(index) - band / 2"
            :y="top"
            :width="band"
            :height="bottom - top"
            :class="hovered === index ? 'fill-(--ui-bg-elevated)' : 'fill-transparent'"
          />
          <path
            :d="column(center(index) - bar - 1, y(sprint.planned), bottom)"
            class="fill-series-2"
          />
          <path
            :d="column(center(index) + 1, y(sprint.completed), bottom)"
            class="fill-series-1"
          />
        </g>
        <line
          :x1="left"
          :x2="right"
          :y1="y(average)"
          :y2="y(average)"
          class="pointer-events-none stroke-(--ui-text-muted)"
          stroke-width="1.5"
          stroke-dasharray="6 4"
        />
        <text
          :x="right"
          :y="top - 10"
          text-anchor="end"
          class="fill-(--ui-text-muted) text-xs"
        >
          {{ t('chart.average', { average }) }}
        </text>
      </template>
    </ChartPlot>
    <ChartTable
      :columns="[t('card.sprint'), t(`chart.plannedColumn.${unit}`), t(`chart.completedColumn.${unit}`)]"
      :rows="sprints.map(sprint => [sprint.name, sprint.planned, sprint.completed])"
    />
  </div>
</template>
