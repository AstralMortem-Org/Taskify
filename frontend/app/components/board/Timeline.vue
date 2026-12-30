<script setup lang="ts">
import type { Card } from '~/types/api'

interface Row {
  card: Card
  isChild: boolean
  from: number
  to: number
}

const props = defineProps<{ matches: (card: Card) => boolean }>()
const { board, plan, people, loadPlan } = useBoard()
const attempt = useErrorToast()
const route = useRoute()
const loaded = ref(false)
const scroller = useTemplateRef('scroller')

watch(board, async () => {
  if (!board.value || !await attempt(loadPlan) || loaded.value) return
  loaded.value = true
  await nextTick()
  showToday()
}, { immediate: true })
onUnmounted(() => {
  plan.value = []
})

function showToday() {
  scroller.value?.scrollTo({ left: x(today) - 160 })
}

const DAY_MS = 24 * 60 * 60 * 1000
const scale = ref(16) // pixels a day
const scales = [{ value: 32, label: t('timeline.weeks') }, { value: 16, label: t('timeline.months') }, { value: 5, label: t('timeline.quarters') }]
watch(scale, showToday, { flush: 'post' })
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

// Sprints with both dates, drawn above the cards.
const sprints = computed(() => board.value?.sprints.flatMap(({ id, name, status, start_date, end_date }) =>
  start_date && end_date ? [{ id, name, isActive: status === 'active', from: dayNumber(start_date), to: dayNumber(end_date) }] : []) ?? [])

function spanOf({ from, to }: { from: number, to: number }) {
  return { left: `calc(var(--names) + ${x(from)}px)`, width: `${Math.max(6, x(to + 1) - x(from) - 2)}px` }
}

const looks = {
  open: 'border-primary bg-[color-mix(in_oklab,var(--ui-primary)_15%,var(--ui-bg))]',
  overdue: 'border-error bg-[color-mix(in_oklab,var(--ui-error)_15%,var(--ui-bg))]',
  done: 'border-success bg-[color-mix(in_oklab,var(--ui-success)_15%,var(--ui-bg))]'
}
function lookOf({ card, to }: Row) {
  if (card.is_completed) return looks.done
  return card.due_date && to < today ? looks.overdue : looks.open
}

function progressOf({ is_completed, counts }: Card) {
  if (is_completed) return 100
  return counts?.subtasks_total ? counts.subtasks_done / counts.subtasks_total * 100 : 0
}

function assigneeOf(card: Card) {
  return people.value.find(person => person.id === card.assigned_to_id)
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
      <span class="flex items-center gap-1.5"><span class="h-2 w-4 rounded-full bg-inverted" /> {{ t('timeline.epic') }}</span>
      <span
        v-for="(look, name) in looks"
        :key="name"
        class="flex items-center gap-1.5"
      ><span
        class="h-3.5 w-4 rounded-xs border-l-3"
        :class="look"
      /> {{ t(`timeline.${name}`) }}</span>
      <div class="ml-auto flex items-center gap-2">
        <UButton
          :label="t('timeline.today')"
          color="neutral"
          variant="outline"
          size="sm"
          @click="showToday"
        />
        <UFieldGroup
          size="sm"
          role="group"
          :aria-label="t('timeline.scale')"
        >
          <UButton
            v-for="item in scales"
            :key="item.value"
            :label="item.label"
            color="neutral"
            :variant="scale === item.value ? 'subtle' : 'outline'"
            :aria-pressed="scale === item.value"
            @click="scale = item.value"
          />
        </UFieldGroup>
      </div>
    </div>
    <div
      ref="scroller"
      tabindex="0"
      role="region"
      :aria-label="t('board.timeline')"
      class="max-h-[max(24rem,calc(100dvh-18rem))] overflow-auto rounded-xl bg-default text-default ring ring-default outline-primary focus-visible:outline-2"
    >
      <div
        class="relative"
        :style="{ width: `calc(var(--names) + ${x(last + 1)}px)` }"
        style="--names: clamp(8rem, 30vw, 17rem)"
      >
        <div class="sticky top-0 z-20 border-b border-default bg-default text-xs text-muted">
          <div class="flex h-7 items-center">
            <div class="sticky left-0 z-10 h-full w-(--names) shrink-0 border-r border-default bg-default" />
            <div
              v-for="month in months"
              :key="month.from"
              class="shrink-0 px-1.5 font-medium whitespace-nowrap text-default"
              :style="{ width: `${month.width}px` }"
            >
              <span
                v-if="month.width > 40"
                class="sticky left-[calc(var(--names)+0.375rem)]"
              >{{ month.label }}</span>
            </div>
          </div>
          <div class="relative h-6">
            <div class="sticky left-0 z-10 h-full w-(--names) border-r border-default bg-default" />
            <span
              v-for="week in weeks"
              :key="week"
              class="absolute top-0.5 pl-1.5 tabular-nums"
              :style="{ left: `calc(var(--names) + ${x(week)}px)` }"
            >{{ new Date(week * DAY_MS).getUTCDate() }}</span>
            <span
              class="absolute top-0.5 -translate-x-1/2 rounded-full bg-primary px-2 py-px font-medium text-inverted"
              :style="{ left: `calc(var(--names) + ${x(today)}px)` }"
            >{{ t('timeline.today') }}</span>
          </div>
          <div
            v-if="sprints.length"
            class="relative h-7"
          >
            <div class="sticky left-0 z-10 flex h-full w-(--names) items-center border-r border-default bg-default px-3">
              {{ t('timeline.sprints') }}
            </div>
            <span
              v-for="sprint in sprints"
              :key="sprint.id"
              class="absolute top-0.5 h-5 overflow-clip rounded px-1.5 leading-5"
              :class="sprint.isActive ? 'bg-primary/15 font-medium text-highlighted' : 'bg-elevated text-default'"
              :style="spanOf(sprint)"
              :title="sprint.name"
            ><span class="sticky left-[calc(var(--names)+0.375rem)] block w-fit max-w-full truncate">{{ sprint.name }}</span></span>
          </div>
        </div>
        <div
          class="pointer-events-none absolute inset-y-0 left-(--names)"
          aria-hidden="true"
        >
          <div
            v-for="week in weeks"
            :key="week"
            class="absolute inset-y-0 w-px bg-elevated"
            :style="{ left: `${x(week)}px` }"
          />
          <div
            class="absolute inset-y-0 w-px bg-primary"
            :style="{ left: `${x(today)}px` }"
          />
        </div>
        <ul>
          <li
            v-for="row in rows"
            :key="row.card.id"
            class="group flex h-10 items-center border-b border-default last:border-0"
          >
            <NuxtLink
              :to="{ query: { ...route.query, card: row.card.number } }"
              :aria-label="describe(row)"
              :title="describe(row)"
              class="sticky left-0 z-10 flex h-full w-(--names) shrink-0 items-center gap-2 border-r border-default bg-default px-3 text-sm -outline-offset-2 outline-primary group-hover:bg-muted focus-visible:outline-2"
              :class="{ 'pl-7': row.isChild, 'font-semibold': row.card.type === 'epic' }"
            >
              <UIcon
                :name="cardTypes[row.card.type].icon"
                class="shrink-0"
                :class="cardTypes[row.card.type].color"
              />
              <span class="min-w-0 flex-1 truncate">{{ row.card.title }}</span>
              <UserAvatar
                v-if="assigneeOf(row.card)"
                :person="assigneeOf(row.card)!"
                size="2xs"
                class="hidden sm:inline-flex"
              />
            </NuxtLink>
            <NuxtLink
              :to="{ query: { ...route.query, card: row.card.number } }"
              tabindex="-1"
              aria-hidden="true"
              :title="describe(row)"
              class="absolute overflow-clip hover:brightness-95"
              :class="row.card.type === 'epic' ? 'h-2.5 rounded-full bg-accented' : ['h-6 rounded border-l-3 px-1.5 text-xs/6 text-highlighted', lookOf(row)]"
              :style="spanOf(row)"
            >
              <span
                v-if="row.card.type === 'epic'"
                class="block h-full rounded-full bg-inverted"
                :style="{ width: `${progressOf(row.card)}%` }"
              />
              <!-- Stays in sight when the start of the bar has been scrolled away. -->
              <span
                v-else-if="x(row.to + 1) - x(row.from) > 60"
                class="sticky left-[calc(var(--names)+0.375rem)] block w-fit max-w-full truncate"
              >{{ row.card.title }}</span>
            </NuxtLink>
          </li>
        </ul>
      </div>
    </div>
    <p
      v-if="undated > 0"
      class="text-sm text-muted"
    >
      {{ t('timeline.undated', {}, undated) }}
    </p>
  </div>
</template>
