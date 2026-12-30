<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import type { Card, SavedView } from '~/types/api'

const props = defineProps<{ cards: Card[], matches: (card: Card) => boolean }>()
const { board, filter, people, canEdit, saveView, removeView } = useBoard()
const naming = ref(false)
const deleting = ref<SavedView | null>(null)

const count = computed(() => countFilters(filter.value))
const isActive = computed(() => count.value > 0 || !!filter.value.text.trim())

const personItems = computed(() => people.value.map(person => ({
  value: person.id, label: personName(person), avatar: { src: avatarSrc(person), alt: personName(person) }
})))
const labelItems = computed(() => board.value?.labels.map(label => ({ value: label.id, label: label.name })) ?? [])
const epicItems = computed(() => board.value?.epics.map(epic => ({ value: epic.id, label: epic.title })) ?? [])
const dueItems = [
  { value: 'overdue' as const, label: t('filters.overdue') },
  { value: 'week' as const, label: t('filters.week') },
  { value: 'none' as const, label: t('filters.undated') }
]

const viewItems = computed<DropdownMenuItem[][]>(() => [
  board.value!.views.map(view => ({
    label: view.name,
    icon: 'i-lucide-bookmark',
    onSelect: () => {
      filter.value = structuredClone(toRaw(view.filter))
    }
  })),
  canEdit.value
    ? [
        { label: t('filters.save'), icon: 'i-lucide-bookmark-plus', disabled: !isActive.value, onSelect: () => {
          naming.value = true
        } },
        ...(board.value!.views.length
          ? [{ label: t('filters.deleteView'), icon: 'i-lucide-trash-2', children: board.value!.views.map(view => ({
              label: view.name,
              color: 'error' as const,
              onSelect: () => {
                deleting.value = view
              }
            })) }]
          : [])
      ]
    : []
])
</script>

<template>
  <div
    v-if="board"
    class="flex flex-wrap items-center gap-2"
    role="search"
  >
    <UInput
      v-model="filter.text"
      icon="i-lucide-search"
      :placeholder="t('filters.placeholder')"
      :aria-label="t('filters.byText')"
      maxlength="255"
      class="w-full sm:w-48"
    />
    <UPopover>
      <UButton
        :label="count ? t('filters.titleCount', { count }) : t('filters.title')"
        icon="i-lucide-list-filter"
        color="neutral"
        variant="outline"
      />
      <template #content>
        <div class="flex w-72 flex-col gap-3 p-4">
          <UFormField :label="t('filters.assignee')">
            <USelectMenu
              v-model="filter.assignee_ids"
              :items="personItems"
              value-key="value"
              multiple
              :placeholder="t('filters.anybody')"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('filters.label')">
            <USelectMenu
              v-model="filter.label_ids"
              :items="labelItems"
              value-key="value"
              multiple
              :placeholder="t('common.any')"
              class="w-full"
            />
          </UFormField>
          <UFormField
            v-if="epicItems.length"
            :label="t('card.epic')"
          >
            <USelectMenu
              v-model="filter.parent_ids"
              :items="epicItems"
              value-key="value"
              multiple
              :placeholder="t('common.any')"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('card.type')">
            <USelect
              v-model="filter.types"
              :items="toItems(cardTypes)"
              multiple
              :placeholder="t('common.any')"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('card.priority')">
            <USelect
              v-model="filter.priorities"
              :items="toItems(cardPriorities)"
              multiple
              :placeholder="t('common.any')"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('filters.due')">
            <USelect
              :model-value="filter.due ?? undefined"
              :items="dueItems"
              :placeholder="t('filters.anyTime')"
              class="w-full"
              @update:model-value="value => filter.due = value"
            />
          </UFormField>
        </div>
      </template>
    </UPopover>
    <UDropdownMenu
      v-if="canEdit || board.views.length"
      :items="viewItems"
    >
      <UButton
        :label="t('filters.views')"
        icon="i-lucide-bookmark"
        color="neutral"
        variant="outline"
      />
    </UDropdownMenu>
    <template v-if="isActive">
      <UButton
        :label="t('common.clear')"
        icon="i-lucide-x"
        color="neutral"
        variant="link"
        class="text-inherit"
        @click="filter = emptyFilter()"
      />
      <span
        class="text-sm"
        role="status"
      >{{ t('filters.shown', { shown: cards.filter(props.matches).length, total: cards.length }) }}</span>
    </template>
    <InlineTitle
      v-if="naming"
      :label="t('filters.viewName')"
      class="sm:w-48"
      :save="saveView"
      @close="naming = false"
    />
    <DeleteModal
      v-if="deleting"
      :open="true"
      :title="t('filters.deleteViewTitle')"
      :name="deleting.name"
      :action="() => removeView(deleting!)"
      @update:open="deleting = null"
    />
  </div>
</template>
