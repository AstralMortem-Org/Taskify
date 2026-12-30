<script setup lang="ts">
import type { Burndown } from '~/types/api'

const props = defineProps<{ data: Burndown, unit: 'points' | 'cards' }>()
const plot = ref({ left: 0, right: 1 })
const hovered = ref<number | null>(null)

const points = computed(() => props.data.points.map(point => ({
  time: new Date(point.moment).getTime(),
  left: props.unit === 'points' ? point.points - point.done_points : point.cards - point.done_cards,
  all: props.unit === 'points' ? point.points : point.cards
})))
const start = computed(() => points.value[0]!.time)
const planned = computed(() => props.data.ends_at ? new Date(props.data.ends_at).getTime() : null)
const end = computed(() => Math.max(points.value.at(-1)!.time, planned.value ?? 0, start.value + 1))

function x(time: number) {
  return plot.value.left + (time - start.value) / (end.value - start.value) * (plot.value.right - plot.value.left)
}
function dayOf(index: number) {
  // The end of a day is midnight, which already belongs to the next one.
  const time = points.value[index]!.time
  return index ? new Date(time - 1).toLocaleDateString(dateLocale(), { day: 'numeric', month: 'short' }) : t('chart.start')
}
const xTicks = computed(() => {
  const room = Math.max(2, Math.floor((plot.value.right - plot.value.left) / 90))
  return Array.from({ length: room }, (_, index) => {
    const time = start.value + (end.value - start.value) * (index + 0.5) / room
    return { x: x(time), label: new Date(time).toLocaleDateString(dateLocale(), { day: 'numeric', month: 'short' }) }
  }).filter((tick, index, all) => tick.label !== all[index - 1]?.label)
})
const tip = computed(() => {
  const point = hovered.value === null ? undefined : points.value[hovered.value]
  return point && {
    x: x(point.time),
    title: dayOf(hovered.value!),
    rows: [
      { value: String(point.left), label: t(`chart.left.${props.unit}`), color: 'var(--color-series-1)' },
      { value: String(point.all), label: t('chart.inSprint') }
    ]
  }
})

function onMove(position: number) {
  const distances = points.value.map(point => Math.abs(x(point.time) - position))
  hovered.value = distances.indexOf(Math.min(...distances))
}

function onKey(step: number) {
  hovered.value = Math.min(points.value.length - 1, Math.max(0, (hovered.value ?? -1) + step))
}
</script>

<template>
  <div class="flex flex-col gap-2">
    <ChartPlot
      :label="t(`chart.burndownLabel.${unit}`, { left: points.at(-1)!.left, all: points.at(-1)!.all })"
      :max="Math.max(...points.map(point => point.left))"
      :x-ticks="xTicks"
      :tip="tip"
      tabindex="0"
      class="rounded outline-primary focus-visible:outline-2"
      @resize="size => plot = size"
      @move="onMove"
      @leave="hovered = null"
      @blur="hovered = null"
      @keydown.left.prevent="onKey(-1)"
      @keydown.right.prevent="onKey(1)"
    >
      <template #default="{ y, top, bottom, right }">
        <template v-if="planned">
          <line
            :x1="x(start)"
            :y1="y(points[0]!.left)"
            :x2="x(planned)"
            :y2="y(0)"
            class="stroke-(--ui-text-muted)"
            stroke-width="1.5"
            stroke-dasharray="6 4"
          />
          <text
            :x="right"
            :y="top - 10"
            text-anchor="end"
            class="fill-(--ui-text-muted) text-xs"
          >
            {{ t('chart.evenPace') }}
          </text>
        </template>
        <line
          v-if="tip"
          :x1="tip.x"
          :x2="tip.x"
          :y1="top"
          :y2="bottom"
          class="stroke-(--ui-border-accented)"
        />
        <polygon
          :points="[`${x(start)},${bottom}`, ...points.map(point => `${x(point.time)},${y(point.left)}`), `${x(points.at(-1)!.time)},${bottom}`].join(' ')"
          class="fill-series-1/10"
        />
        <polyline
          :points="points.map(point => `${x(point.time)},${y(point.left)}`).join(' ')"
          fill="none"
          class="stroke-series-1"
          stroke-width="2"
          stroke-linejoin="round"
          stroke-linecap="round"
        />
        <circle
          :cx="x((points[hovered ?? -1] ?? points.at(-1)!).time)"
          :cy="y((points[hovered ?? -1] ?? points.at(-1)!).left)"
          r="4"
          class="fill-series-1 stroke-(--ui-bg)"
          stroke-width="2"
        />
      </template>
    </ChartPlot>
    <ChartTable
      :columns="[t('chart.day'), t(`chart.leftColumn.${unit}`), t(`chart.allColumn.${unit}`)]"
      :rows="points.map((point, index) => [dayOf(index), point.left, point.all])"
    />
  </div>
</template>
