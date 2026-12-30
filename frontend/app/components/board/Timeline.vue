<script setup lang="ts">
import type { Card } from '~/types/api'

interface Row {
  card: Card
  isChild: boolean
  from: number
  to: number
}

const props = defineProps<{ matches: (card: Card) => boolean }>()
const { board, plan, loadPlan } = useBoard()
const attempt = useErrorToast()
const route = useRoute()
const loaded = ref(false)
const scroller = useTemplateRef('scroller')

watch(board, async () => {
  if (!board.value || !await attempt(loadPlan) || loaded.value) return
  loaded.value = true
  await nextTick()
  scroller.value?.scrollTo({ left: x(today) - 160 })
}, { immediate: true })
onUnmounted(() => {
  plan.value = []
})

const DAY_MS = 24 * 60 * 60 * 1000
const scale = ref(16) // pixels a day
const scales = [{ value: 32, label: t('timeline.weeks') }, { value: 16, label: t('timeline.months') }, { value: 5, label: t('timeline.quarters') }]
const dayNumber = (day: string) => Math.floor(Date.parse(day.slice(0, 10)) / DAY_MS)
const today = dayNumber(toDay(new Date()))

// From its own dates, or those of its sprint.
function datesOf(card: Card) {
  const sprint = board.value?.sprints.find(sprint => sprint.id === card.sprint_id)
  const start = card.start_date ?? (card.due_date ? null : sprint?.start_date)
  const end = card.due_date ?? (card.start_date ? null : sprint?.end_date)
  if (!start && !end) return null
  const from = dayNumber((start ?? end)!)
  return { from, to: Math.max(from, dayNumber((end ?? start)!)) }
}

const rows = computed(() => {
  const dated = plan.value.filter(card => card.type !== 'epic' && props.matches(card))
    .flatMap((card) => {
      const dates = datesOf(card)
      return dates ? [{ card, isChild: false, ...dates }] : []
    })
    .sort((a, b) => a.from - b.from)
  const epics = plan.value.filter(card => card.type === 'epic')
  const result: Row[] = []
  for (const epic of epics) {
    const children = dated.filter(row => row.card.parent_id === epic.id).map(row => ({ ...row, isChild: true }))
    const own = datesOf(epic) ?? (children.length
      ? { from: Math.min(...children.map(row => row.from)), to: Math.max(...children.map(row => row.to)) }
      : null)
    if (own && (children.length || props.matches(epic))) result.push({ card: epic, isChild: false, ...own }, ...children)
  }
  const shown = new Set(result.map(row => row.card.id))
  return [...result, ...dated.filter(row => !shown.has(row.card.id))]
})
const undated = computed(() => plan.value.filter(props.matches).length - rows.value.filter(row => props.matches(row.card)).length)

// A due date typed with a wrong year must not make the page kilometres wide.
const first = computed(() => Math.max(today - 365, Math.min(today - 14, ...rows.value.map(row => row.from - 7))))
const last = computed(() => Math.min(today + 730, Math.max(today + 45, ...rows.value.map(row => row.to + 14))))
function x(day: number) {
  return (Math.min(Math.max(day, first.value), last.value + 1) - first.value) * scale.value
}

const months = computed(() => {
  const result = []
  const date = new Date(first.value * DAY_MS)
  while (date.getTime() / DAY_MS <= last.value) {
    const from = date.getTime() / DAY_MS
    const label: string = date.toLocaleDateString(dateLocale(), { month: 'short', year: date.getUTCMonth() && result.length ? undefined : 'numeric', timeZone: 'UTC' })
    date.setUTCMonth(date.getUTCMonth() + 1, 1)
    result.push({ from, label, width: x(date.getTime() / DAY_MS) - x(from) })
  }
  return result
})
// Mondays; day 0, 1 January 1970, was a Thursday.
const weeks = computed(() => scale.value < 16
  ? []
  : Array.from({ length: last.value - first.value + 1 }, (_, index) => first.value + index).filter(day => (day + 3) % 7 === 0))

function describe({ card, from, to }: Row) {
  const day = (value: number) => formatDay(new Date(value * DAY_MS).toISOString().slice(0, 10))
  return `${board.value?.key}-${card.number} ${card.title}: ${from === to ? day(from) : `${day(from)} – ${day(to)}`}`
}

function colorOf({ card, to }: Row) {
  if (card.is_completed) return 'bg-success'
  if (card.due_date && to < today) return 'bg-error'
  return card.type === 'epic' ? 'bg-inverted' : 'bg-primary'
}
</script>

<template>
  <USkeleton
    v-if="!loaded"
    class="h-64"
  />
  <UEmpty
    v-else-if="!rows.length"
    variant="naked"
    icon="i-lucide-chart-gantt"
    :title="t('timeline.empty')"
    :description="t('timeline.emptyText')"
  />
  <div
    v-else
    class="flex flex-col gap-3"
  >
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
      <span
        v-for="item in [['bg-inverted', t('timeline.epic')], ['bg-primary', t('timeline.open')], ['bg-error', t('timeline.overdue')], ['bg-success', t('timeline.done')]]"
        :key="item[1]"
        class="flex items-center gap-1.5"
      ><span
        class="size-3 rounded-xs"
        :class="item[0]"
      /> {{ item[1] }}</span>
      <USelect
        v-model="scale"
        :items="scales"
        :aria-label="t('timeline.scale')"
        class="ml-auto w-32"
      />
    </div>
    <div
      ref="scroller"
      tabindex="0"
      role="region"
      :aria-label="t('board.timeline')"
      class="overflow-x-auto rounded-xl bg-default text-default outline-primary focus-visible:outline-2"
    >
      <div
        class="relative"
        :style="{ width: `calc(var(--names) + ${x(last + 1)}px)` }"
        style="--names: clamp(7rem, 30vw, 14rem)"
      >
        <div class="flex h-8 items-center border-b border-default text-xs text-muted">
          <div class="sticky left-0 z-20 h-full w-(--names) shrink-0 border-r border-default bg-default" />
          <div
            v-for="month in months"
            :key="month.from"
            class="shrink-0 truncate border-r border-default px-1.5 leading-8"
            :style="{ width: `${month.width}px` }"
          >
            {{ month.width > 40 ? month.label : '' }}
          </div>
        </div>
        <div
          class="pointer-events-none absolute inset-y-0 top-8 left-(--names)"
          aria-hidden="true"
        >
          <div
            v-for="week in weeks"
            :key="week"
            class="absolute inset-y-0 w-px bg-elevated"
            :style="{ left: `${x(week)}px` }"
          />
          <div
            class="absolute inset-y-0 w-0.5 bg-error"
            :style="{ left: `${x(today)}px` }"
          />
        </div>
        <ul>
          <li
            v-for="row in rows"
            :key="row.card.id"
            class="flex h-9 items-center border-b border-default"
          >
            <NuxtLink
              :to="{ query: { ...route.query, card: row.card.number } }"
              :aria-label="describe(row)"
              :title="describe(row)"
              class="sticky left-0 z-10 flex h-full w-(--names) shrink-0 items-center gap-1.5 border-r border-default bg-default px-2 text-sm outline-primary hover:underline focus-visible:outline-2"
              :class="{ 'pl-6': row.isChild, 'font-semibold': row.card.type === 'epic' }"
            >
              <UIcon
                :name="cardTypes[row.card.type].icon"
                class="shrink-0"
                :class="cardTypes[row.card.type].color"
              />
              <span class="truncate">{{ row.card.title }}</span>
            </NuxtLink>
            <NuxtLink
              :to="{ query: { ...route.query, card: row.card.number } }"
              tabindex="-1"
              aria-hidden="true"
              :title="describe(row)"
              class="absolute rounded hover:brightness-90"
              :class="[colorOf(row), row.card.type === 'epic' ? 'h-2.5' : 'h-5']"
              :style="{ left: `calc(var(--names) + ${x(row.from)}px)`, width: `${Math.max(6, x(row.to + 1) - x(row.from) - 2)}px` }"
            />
          </li>
        </ul>
      </div>
    </div>
    <p
      v-if="undated > 0"
      class="text-sm"
    >
      {{ t('timeline.undated', {}, undated) }}
    </p>
  </div>
</template>
