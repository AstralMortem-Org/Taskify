<script setup lang="ts">
// The frame of a chart: size, value axis, tooltip. The marks go in the default slot.
export interface ChartTip {
  x: number
  title: string
  rows: { value: string, label: string, color?: string }[]
}

const props = defineProps<{ label: string, max: number, tip?: ChartTip | null, xTicks: { x: number, label: string }[] }>()
const emit = defineEmits<{ resize: [plot: { left: number, right: number }], move: [x: number], leave: [] }>()

const HEIGHT = 260
const TOP = 24
const BOTTOM = HEIGHT - 28
const LEFT = 36
const MARGIN = 16

const root = useTemplateRef('root')
const width = ref(600)
onMounted(() => {
  const observer = new ResizeObserver(([entry]) => {
    width.value = entry!.contentRect.width
  })
  observer.observe(root.value!)
  onUnmounted(() => observer.disconnect())
})
const right = computed(() => Math.max(width.value - MARGIN, LEFT + 1))
watch(right, right => emit('resize', { left: LEFT, right }), { immediate: true })

const ticks = computed(() => niceTicks(props.max))
function y(value: number) {
  return BOTTOM - value / ticks.value.at(-1)! * (BOTTOM - TOP)
}

function onMove(event: PointerEvent) {
  emit('move', event.clientX - root.value!.getBoundingClientRect().left)
}
</script>

<template>
  <div
    ref="root"
    class="relative"
  >
    <svg
      :width="width"
      :height="HEIGHT"
      class="block max-w-full"
      role="group"
      :aria-label="label"
      @pointermove="onMove"
      @pointerleave="emit('leave')"
    >
      <g class="fill-(--ui-text-muted) text-xs tabular-nums">
        <template
          v-for="tick in ticks"
          :key="tick"
        >
          <line
            :x1="LEFT"
            :x2="right"
            :y1="y(tick)"
            :y2="y(tick)"
            class="stroke-(--ui-border)"
          />
          <text
            :x="LEFT - 8"
            :y="y(tick) + 4"
            text-anchor="end"
          >{{ tick.toLocaleString(dateLocale()) }}</text>
        </template>
        <text
          v-for="tick in xTicks"
          :key="tick.x"
          :x="tick.x"
          :y="HEIGHT - 8"
          text-anchor="middle"
        >{{ tick.label }}</text>
      </g>
      <slot
        :y="y"
        :top="TOP"
        :bottom="BOTTOM"
        :left="LEFT"
        :right="right"
      />
    </svg>
    <div
      v-if="tip"
      class="pointer-events-none absolute top-6 z-10 rounded-md bg-default px-3 py-2 text-sm whitespace-nowrap shadow-lg ring ring-default"
      :style="tip.x > width / 2 ? { right: `${width - tip.x + 12}px` } : { left: `${tip.x + 12}px` }"
    >
      <p class="text-xs text-muted">
        {{ tip.title }}
      </p>
      <p
        v-for="row in tip.rows"
        :key="row.label"
        class="flex items-center gap-2"
      >
        <span
          v-if="row.color"
          class="h-0.5 w-3 rounded-full"
          :style="{ backgroundColor: row.color }"
        />
        <strong>{{ row.value }}</strong> <span class="text-muted">{{ row.label }}</span>
      </p>
    </div>
  </div>
</template>
