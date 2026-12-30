<script setup lang="ts">
const { parts, minutes, workday } = defineProps<{ parts: PeriodPart[], minutes: Record<string, number>, workday: number }>()
const plot = ref({ left: 0, right: 1 })
const hovered = ref<number | null>(null)

const bars = computed(() => parts.map((part) => {
  const spent = minutes[part.key] ?? 0
  const norm = part.workdays * workday
  return { ...part, spent, norm, over: Math.max(0, spent - norm) }
}))
const band = computed(() => (plot.value.right - plot.value.left) / bars.value.length)
const width = computed(() => Math.min(40, band.value * 0.7))
function center(index: number) {
  return plot.value.left + band.value * (index + 0.5)
}
const xTicks = computed(() => {
  const every = Math.ceil((bars.value.length > 12 ? 22 : 34) / band.value)
  return bars.value.flatMap((bar, index) => index % every ? [] : [{ x: center(index), label: bar.label }])
})
const tip = computed(() => {
  const bar = hovered.value === null ? undefined : bars.value[hovered.value]
  return bar && {
    x: center(hovered.value!),
    title: bar.title,
    rows: [
      { value: formatMinutes(bar.spent), label: t('time.logged'), color: 'var(--color-series-1)' },
      ...bar.over ? [{ value: formatMinutes(bar.over), label: t('time.over'), color: 'var(--color-series-2)' }] : [],
      ...bar.norm ? [{ value: formatMinutes(bar.norm), label: t('time.norm') }] : []
    ]
  }
})

// Rounded at the top, square on the baseline.
function column(x: number, top: number, bottom: number) {
  const radius = Math.max(0, Math.min(4, bottom - top))
  return `M${x},${bottom}V${top + radius}Q${x},${top} ${x + radius},${top}H${x + width.value - radius}Q${x + width.value},${top} ${x + width.value},${top + radius}V${bottom}Z`
}
</script>

<template>
  <div class="flex flex-col gap-2">
    <p class="flex flex-wrap gap-x-4 gap-y-1 text-sm">
      <span class="flex items-center gap-1.5"><span class="size-3 rounded-xs bg-series-1" /> {{ t('time.logged') }}</span>
      <span class="flex items-center gap-1.5"><span class="size-3 rounded-xs bg-series-2" /> {{ t('time.over') }}</span>
      <span class="flex items-center gap-1.5"><span class="w-4 border-t-2 border-dashed border-inverted" /> {{ t('time.norm') }}</span>
    </p>
    <ChartPlot
      :label="t('time.chart')"
      :max="Math.max(...bars.map(bar => Math.max(bar.spent, bar.norm))) / 60"
      :x-ticks="xTicks"
      :tip="tip"
      @resize="size => plot = size"
      @leave="hovered = null"
    >
      <template #default="{ y, top, bottom }">
        <g
          v-for="(bar, index) in bars"
          :key="bar.key"
          tabindex="0"
          role="img"
          :aria-label="t('time.bar', { day: bar.title, time: formatMinutes(bar.spent), norm: formatMinutes(bar.norm) })"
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
            v-if="bar.over"
            :d="column(center(index) - width / 2, y(bar.spent / 60), y(bar.norm / 60) - (bar.norm ? 2 : 0))"
            class="fill-series-2"
          />
          <rect
            v-if="bar.over && bar.norm"
            :x="center(index) - width / 2"
            :y="y(bar.norm / 60)"
            :width="width"
            :height="bottom - y(bar.norm / 60)"
            class="fill-series-1"
          />
          <path
            v-else-if="bar.spent && !bar.over"
            :d="column(center(index) - width / 2, y(bar.spent / 60), bottom)"
            class="fill-series-1"
          />
          <line
            v-if="bar.norm"
            :x1="center(index) - band / 2"
            :x2="center(index) + band / 2"
            :y1="y(bar.norm / 60)"
            :y2="y(bar.norm / 60)"
            class="stroke-(--ui-text)"
            stroke-width="1.5"
            stroke-dasharray="4 3"
          />
        </g>
      </template>
    </ChartPlot>
    <ChartTable
      :columns="[t('time.day'), t('time.logged'), t('time.norm')]"
      :rows="bars.map(bar => [bar.title, formatMinutes(bar.spent), formatMinutes(bar.norm)])"
    />
  </div>
</template>
