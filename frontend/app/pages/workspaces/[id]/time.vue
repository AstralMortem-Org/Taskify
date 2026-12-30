<script setup lang="ts">
import type { TimeReport } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('time.title') })

const route = useRoute()
const id = route.params.id as string
const api = useApi()
const { user } = useAuth()
const { workspaces } = useWorkspaces()
const attempt = useErrorToast()

const workspace = computed(() => workspaces.value?.find(item => item.id === id))
const workday = computed(() => workspace.value?.workday_minutes ?? 0)

const kind = ref<PeriodKind>('week')
const step = ref(0)
const period = computed(() => periodOf(kind.value, toDay(new Date()), step.value))
const kinds = [
  { value: 'week' as const, label: t('time.week') },
  { value: 'month' as const, label: t('time.month') },
  { value: 'year' as const, label: t('time.year') }
]
function setKind(value: PeriodKind) {
  kind.value = value
  step.value = 0
}

const memberId = ref(user.value!.id)
const report = ref<TimeReport | null>(null)
let latest = 0
watch([period, memberId], () => attempt(async () => {
  const request = ++latest
  const { start, days } = period.value
  const loaded = await api<TimeReport>('/worklogs/report', { query: { workspace_id: id, start, days, member_id: memberId.value } })
  if (request === latest) report.value = loaded
}), { immediate: true })

const expected = computed(() => period.value.parts.reduce((sum, part) => sum + part.workdays, 0) * workday.value)
const people = computed(() => report.value?.people.map((person) => {
  const minutes: Record<string, number> = {}
  let total = 0
  for (const item of report.value!.days) {
    if (item.user_id !== person.id) continue
    const key = kind.value === 'year' ? item.day.slice(0, 7) : item.day
    minutes[key] = (minutes[key] ?? 0) + item.minutes
    total += item.minutes
  }
  return { person, minutes, total }
}) ?? [])
const chosen = computed(() => people.value.find(item => item.person.id === memberId.value))
const otherCards = computed(() => (chosen.value?.total ?? 0) - (report.value?.cards.reduce((sum, card) => sum + card.minutes, 0) ?? 0))
</script>

<template>
  <div class="flex flex-col gap-4">
    <UCard>
      <div class="flex flex-wrap items-center gap-3">
        <div class="mr-auto min-w-0">
          <h1 class="text-2xl font-bold">
            {{ t('time.title') }}
          </h1>
          <p class="truncate text-sm text-muted">
            {{ workspace?.name }}
          </p>
        </div>
        <USelect
          :model-value="kind"
          :items="kinds"
          :aria-label="t('time.period')"
          class="w-28"
          @update:model-value="setKind"
        />
        <div class="flex items-center gap-1">
          <UButton
            icon="i-lucide-chevron-left"
            color="neutral"
            variant="ghost"
            :aria-label="t('time.previous')"
            @click="step--"
          />
          <span
            class="min-w-40 text-center font-medium"
            aria-live="polite"
          >{{ period.title }}</span>
          <UButton
            icon="i-lucide-chevron-right"
            color="neutral"
            variant="ghost"
            :disabled="step >= 0"
            :aria-label="t('time.next')"
            @click="step++"
          />
        </div>
      </div>
    </UCard>

    <USkeleton
      v-if="!report || !workspace"
      class="h-64"
    />
    <template v-else>
      <UCard>
        <div class="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="text-lg font-bold">
            {{ chosen ? personName(chosen.person) : '' }}
          </h2>
          <p class="flex items-baseline gap-1.5">
            <strong class="text-lg">{{ formatMinutes(chosen?.total ?? 0) }}</strong>
            <span class="text-muted">{{ t('time.ofExpected', { time: formatMinutes(expected) }) }}</span>
          </p>
        </div>
        <ChartTime
          :parts="period.parts"
          :minutes="chosen?.minutes ?? {}"
          :workday="workday"
        />
      </UCard>

      <UCard v-if="report.shows_others">
        <h2 class="mb-4 text-lg font-bold">
          {{ t('time.team') }}
        </h2>
        <div
          class="relative overflow-x-auto"
          tabindex="0"
          role="region"
          :aria-label="t('time.team')"
        >
          <table class="w-full text-sm tabular-nums">
            <thead>
              <tr class="text-muted">
                <th
                  scope="col"
                  class="sticky left-0 bg-default py-2 pr-3 text-left font-medium"
                >
                  {{ t('time.person') }}
                </th>
                <th
                  v-for="part in period.parts"
                  :key="part.key"
                  scope="col"
                  class="px-1.5 text-right font-medium whitespace-nowrap"
                  :title="part.title"
                >
                  {{ part.label }}
                </th>
                <th
                  scope="col"
                  class="pl-3 text-right font-medium"
                >
                  {{ t('time.sum') }}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="{ person, minutes, total } in people"
                :key="person.id"
                class="border-t border-default"
              >
                <th
                  scope="row"
                  class="sticky left-0 bg-default pr-3 text-left font-normal"
                >
                  <UButton
                    :label="personName(person)"
                    color="neutral"
                    :variant="person.id === memberId ? 'soft' : 'ghost'"
                    size="sm"
                    :aria-pressed="person.id === memberId"
                    class="my-1 max-w-32 sm:max-w-48"
                    :ui="{ label: 'truncate' }"
                    @click="memberId = person.id"
                  />
                </th>
                <td
                  v-for="part in period.parts"
                  :key="part.key"
                  class="px-1.5 text-right whitespace-nowrap"
                >
                  <span
                    v-if="minutes[part.key]"
                    :class="minutes[part.key]! > part.workdays * workday ? 'font-bold text-warning' : minutes[part.key] === part.workdays * workday ? 'text-success' : ''"
                    :title="minutes[part.key]! > part.workdays * workday ? t('time.over') : undefined"
                  >{{ formatHours(minutes[part.key]!) }}</span>
                  <span
                    v-else
                    class="text-dimmed"
                  >–</span>
                </td>
                <td class="pl-3 text-right font-bold whitespace-nowrap">
                  {{ formatHours(total) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="mt-3 text-sm text-muted">
          {{ t('time.teamHint') }}
        </p>
      </UCard>

      <UCard>
        <h2 class="mb-4 text-lg font-bold">
          {{ t('time.byCard') }}
        </h2>
        <ul
          v-if="chosen?.total"
          class="flex flex-col gap-2"
        >
          <li
            v-for="card in report.cards"
            :key="`${card.board_id}-${card.card_number}`"
            class="flex items-baseline justify-between gap-4"
          >
            <ULink
              :to="`/boards/${card.board_id}?card=${card.card_number}`"
              class="min-w-0 wrap-anywhere text-primary"
            >
              {{ card.board_key }}-{{ card.card_number }} {{ card.card_title }}
            </ULink>
            <span class="shrink-0 tabular-nums">{{ formatMinutes(card.minutes) }}</span>
          </li>
          <li
            v-if="otherCards > 0"
            class="flex items-baseline justify-between gap-4 text-muted"
          >
            {{ t('time.otherCards') }}
            <span class="shrink-0 tabular-nums">{{ formatMinutes(otherCards) }}</span>
          </li>
        </ul>
        <p
          v-else
          class="text-sm text-muted"
        >
          {{ t('time.empty') }}
        </p>
        <p
          v-if="!report.shows_others"
          class="mt-4 text-sm text-muted"
        >
          {{ t('time.adminsSee') }}
        </p>
      </UCard>
    </template>
  </div>
</template>
