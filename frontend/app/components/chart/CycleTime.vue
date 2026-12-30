<script setup lang="ts">
import type { CardCycle } from '~/types/api'

const props = defineProps<{ data: CardCycle[], days: number, boardKey: string }>()
const DAY_MS = 24 * 60 * 60 * 1000
const route = useRoute()
const plot = ref({ left: 0, right: 1 })
const hovered = ref<number | null>(null)

const now = Date.now()
const cards = computed(() => props.data.map(({ card, started_at, completed_at }) => {
  const done = new Date(completed_at).getTime()
  return { ...card, done, days: (done - new Date(started_at).getTime()) / DAY_MS }
}))
const typical = computed(() => percentile(cards.value.map(card => card.days), 0.5))
const most = computed(() => percentile(cards.value.map(card => card.days), 0.85))

function x(time: number) {
  const { left, right } = plot.value
  return left + 8 + (1 - (now - time) / (props.days * DAY_MS)) * (right - left - 16)
}
function show(days: number) {
  return days < 1 ? t('chart.hours', { value: Math.max(1, Math.round(days * 24)) }) : t('chart.days', { value: Math.round(days * 10) / 10 })
}
function dayOf(time: number) {
  return new Date(time).toLocaleDateString(dateLocale(), { day: 'numeric', month: 'short' })
}
const xTicks = computed(() => {
  const count = Math.max(2, Math.floor((plot.value.right - plot.value.left) / 110))
  return Array.from({ length: count }, (_, index) => {
    const time = now - props.days * DAY_MS * (1 - (index + 0.5) / count)
    return { x: x(time), label: dayOf(time) }
  })
})
const tip = computed(() => {
  const card = hovered.value === null ? undefined : cards.value[hovered.value]
  return card && {
    x: x(card.done),
    title: t('chart.doneOn', { card: `${props.boardKey}-${card.number}`, date: dayOf(card.done) }),
    rows: [{ value: show(card.days), label: card.title.length > 40 ? `${card.title.slice(0, 40)}…` : card.title }]
  }
})
</script>

<template>
  <div class="flex flex-col gap-2">
    <dl class="flex gap-8">
      <div>
        <dt class="text-sm text-muted">
          {{ t('chart.half') }}
        </dt>
        <dd class="text-2xl font-semibold">
          {{ show(typical) }}
        </dd>
      </div>
      <div>
        <dt class="text-sm text-muted">
          {{ t('chart.most') }}
        </dt>
        <dd class="text-2xl font-semibold">
          {{ show(most) }}
        </dd>
      </div>
    </dl>
    <ChartPlot
      :label="t('chart.cycleLabel')"
      :max="Math.max(...cards.map(card => card.days))"
      :x-ticks="xTicks"
      :tip="tip"
      @resize="size => plot = size"
      @leave="hovered = null"
    >
      <template #default="{ y, left, right }">
        <line
          :x1="left"
          :x2="right"
          :y1="y(most)"
          :y2="y(most)"
          class="stroke-(--ui-text-muted)"
          stroke-width="1.5"
          stroke-dasharray="6 4"
        />
        <text
          :x="right"
          :y="y(most) - 6"
          text-anchor="end"
          class="fill-(--ui-text-muted) text-xs"
        >
          {{ t('chart.mostLine', { time: show(most) }) }}
        </text>
        <NuxtLink
          v-for="(card, index) in cards"
          :key="card.id"
          :to="{ query: { ...route.query, card: card.number } }"
          :aria-label="`${boardKey}-${card.number} ${card.title}: ${show(card.days)}`"
          class="outline-none"
          @pointerenter="hovered = index"
          @pointerleave="hovered = null"
          @focus="hovered = index"
          @blur="hovered = null"
        >
          <circle
            :cx="x(card.done)"
            :cy="y(card.days)"
            r="12"
            fill="transparent"
          />
          <circle
            :cx="x(card.done)"
            :cy="y(card.days)"
            :r="hovered === index ? 6 : 4"
            class="fill-series-1 stroke-(--ui-bg)"
            stroke-width="2"
          />
        </NuxtLink>
      </template>
    </ChartPlot>
    <ChartTable
      :columns="[t('chart.card'), t('chart.done'), t('chart.time')]"
      :rows="cards.map(card => [`${boardKey}-${card.number} ${card.title}`, dayOf(card.done), show(card.days)])"
    />
  </div>
</template>
