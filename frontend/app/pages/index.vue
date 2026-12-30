<script setup lang="ts">
import type { FoundCard } from '~/types/api'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: t('nav.boards') })

const { user } = useAuth()
const groups = useBoardGroups()
const api = useApi()
const attempt = useErrorToast()
const cards = ref<FoundCard[] | null>(null)

onMounted(() => attempt(async () => {
  cards.value = await api<FoundCard[]>('/cards', { query: { my_open: true, limit: 200 } })
}))

const sections = computed(() => dueSections(cards.value ?? []))
const next = computed(() => sections.value.flatMap(section => section.cards).slice(0, 5))
const stats = computed(() => {
  const count = (key: string) => sections.value.find(section => section.key === key)?.cards.length ?? 0
  return [
    { label: t('myWork.overdue'), value: count('overdue'), alarm: count('overdue') > 0 },
    { label: t('myWork.week'), value: count('week') },
    { label: t('home.open'), value: cards.value?.length === 200 ? '200+' : cards.value?.length ?? 0 }
  ]
})
const helpers = computed(() => [
  {
    icon: 'i-lucide-sparkles',
    title: user.value?.mcp_enabled ? t('home.aiOn') : t('home.aiOff'),
    text: user.value?.mcp_enabled ? t('home.aiOnText') : t('home.aiOffText')
  },
  { icon: 'i-lucide-workflow', title: t('home.rules'), text: t('home.rulesText') }
])
</script>

<template>
  <div class="mx-auto flex max-w-7xl flex-col gap-8">
    <h1 class="text-2xl font-semibold tracking-tight">
      {{ user ? t('home.hello', { name: personName(user) }) : t('nav.home') }}
    </h1>
    <div class="grid items-start gap-4 lg:grid-cols-3">
      <UCard class="lg:col-span-2">
        <div class="mb-4 flex items-center justify-between gap-3">
          <h2 class="text-lg font-semibold">
            {{ t('myWork.title') }}
          </h2>
          <UButton
            :label="t('home.all')"
            trailing-icon="i-lucide-arrow-right"
            variant="link"
            to="/my-work"
          />
        </div>
        <USkeleton
          v-if="!cards"
          class="h-40"
        />
        <template v-else>
          <dl class="mb-4 grid grid-cols-3 gap-3">
            <div
              v-for="stat in stats"
              :key="stat.label"
              class="flex flex-col-reverse justify-end rounded-lg bg-muted p-3"
            >
              <dt class="text-sm text-muted">
                {{ stat.label }}
              </dt>
              <dd
                class="text-2xl font-semibold"
                :class="stat.alarm ? 'text-error' : 'text-highlighted'"
              >
                {{ stat.value }}
              </dd>
            </div>
          </dl>
          <ul
            v-if="next.length"
            class="-mx-2 flex flex-col divide-y divide-default"
          >
            <li
              v-for="card in next"
              :key="card.id"
            >
              <TaskRow :card="card" />
            </li>
          </ul>
          <p
            v-else
            class="text-sm text-muted"
          >
            {{ t('myWork.emptyText') }}
          </p>
        </template>
      </UCard>
      <div class="flex flex-col gap-4">
        <UPageCard
          v-for="helper in helpers"
          :key="helper.icon"
          to="/automation"
          :icon="helper.icon"
          :title="helper.title"
          :description="helper.text"
          :highlight="helper.icon === 'i-lucide-sparkles'"
          highlight-color="secondary"
          :ui="{ container: 'p-4 sm:p-5', leadingIcon: 'text-secondary' }"
        />
      </div>
    </div>
    <div
      v-if="!groups"
      class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      :aria-label="t('home.loading')"
      aria-busy="true"
    >
      <USkeleton
        v-for="i in 3"
        :key="i"
        class="h-28 rounded-xl"
      />
    </div>
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <section
        v-for="group in groups"
        :key="group.workspace?.id ?? group.name"
        class="flex flex-col gap-4"
      >
        <h2 class="text-lg font-semibold text-highlighted wrap-anywhere">
          {{ group.name }}
        </h2>
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <UPageCard
            v-for="board in group.boards"
            :key="board.id"
            :to="`/boards/${board.id}`"
            :title="board.title"
            :description="board.description ?? undefined"
            :ui="{ root: 'overflow-hidden outline-primary', container: 'p-4 sm:p-4', header: '-mx-4 -mt-4 mb-3 self-stretch', title: 'truncate', description: 'line-clamp-2', body: 'max-w-full' }"
          >
            <template #header>
              <div
                v-bind="paint(board)"
                class="h-12"
              />
            </template>
          </UPageCard>
        </div>
        <UEmpty
          v-if="!group.boards.length"
          variant="naked"
          :title="t('nav.noBoards')"
          :description="group.canCreate ? t('home.createFirst') : t('home.willAppear')"
        >
          <template
            v-if="group.canCreate"
            #actions
          >
            <BoardForm :workspace-id="group.workspace?.id">
              <UButton
                :label="t('nav.addBoard')"
                icon="i-lucide-plus"
              />
            </BoardForm>
          </template>
        </UEmpty>
      </section>
    </div>
  </div>
</template>
