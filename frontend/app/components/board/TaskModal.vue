<script setup lang="ts">
import type { ApiErrorBody, BoardList, Card, Label } from '~/types/api'

const props = defineProps<{ card: Card, list: BoardList, lists: BoardList[], labels: Label[], boardKey: string, readonly?: boolean }>()
const open = defineModel<boolean>('open', { default: false })
const { board, people, planCard, canManage, editCard, moveCard, removeCard, archiveCard, restoreCard, canEdit, addLabel } = useBoard()
const { detail, load, watchCard } = useCard()
const attempt = useErrorToast()
const toast = useToast()
const route = useRoute()
const formId = useId()
// Public boards show the card alone; people who may only view a board see all of it.
const isPublic = computed(() => props.card.version === undefined)

const locked = computed(() => props.readonly || props.card.is_archived)

function placeOf(card: Card) {
  return card.sprint_id ?? (card.in_backlog ? 'backlog' : 'board')
}

function savedState() {
  const { card } = props
  return {
    title: card.title,
    description: card.description,
    type: card.type,
    priority: card.priority,
    label_ids: [...card.label_ids],
    is_completed: card.is_completed,
    start_date: card.start_date ?? '',
    due_date: card.due_date?.slice(0, 16) ?? '', // what datetime-local accepts
    assigned_to_id: card.assigned_to_id ?? undefined,
    list_id: props.list.id,
    estimate: card.estimate ?? null,
    parent_id: card.parent_id ?? undefined,
    place: placeOf(card)
  }
}
const state = reactive(savedState())
let filled = JSON.stringify(state)
// The version this form was filled from; somebody else may have saved a newer one since.
let version = props.card.version
const outdated = ref(false)

function fill() {
  Object.assign(state, savedState())
  filled = JSON.stringify(state)
  version = props.card.version
  outdated.value = false
}

watch(open, async (isOpen) => {
  if (!isOpen) return
  fill()
  if (isPublic.value) return
  // The board may have been open for hours: show what the card looks like now.
  if (await attempt(() => load(props.card))) follow()
}, { immediate: true })

// Keeps up with other people's changes, unless that would throw away something typed here.
function follow() {
  if (JSON.stringify(state) === filled) fill()
  else if (version !== props.card.version) outdated.value = true
}

// The board has been loaded again, as somebody changed something on it.
watch(() => props.card, async (card) => {
  if (!open.value || isPublic.value) return
  await load(card).catch(() => {})
  follow()
})

function copyLink() {
  return attempt(async () => {
    await navigator.clipboard.writeText(`${location.origin}${route.path}?card=${props.card.number}`)
    toast.add({ title: t('card.linkCopied'), color: 'success' })
  })
}

const columns = computed(() => props.lists.map(list => ({ label: list.title, value: list.id })))
const labelItems = computed(() => props.labels.map(label => ({ label: label.name, value: label.id, color: label.color })))
const assignees = computed(() => {
  const items = people.value.map(person => ({
    value: person.id,
    label: personName(person),
    avatar: { src: avatarSrc(person), alt: personName(person) }
  }))
  const current = props.card.assigned_to_id
  return current && !items.some(item => item.value === current)
    ? [...items, { value: current, label: t('card.formerMember'), avatar: undefined }]
    : items
})

const typeItems = computed(() => toItems(cardTypes).filter(item => item.value !== 'subtask' || props.card.type === 'subtask'))
const epicItems = computed(() => {
  const items = board.value?.epics.map(epic => ({ value: epic.id, label: epic.title })) ?? []
  const parent = detail.value?.parent // may be archived
  return parent?.type === 'epic' && !items.some(item => item.value === parent.id)
    ? [...items, { value: parent.id, label: parent.title }]
    : items
})
const placeItems = computed(() => {
  const items = [
    { value: 'board', label: t('card.onBoard') },
    { value: 'backlog', label: t('board.backlog') },
    ...board.value?.sprints.map(sprint => ({ value: sprint.id, label: sprint.name })) ?? []
  ]
  return items.some(item => item.value === state.place)
    ? items
    : [...items, { value: state.place, label: t('card.completedSprint') }]
})

async function createLabel(name: string) {
  await attempt(async () => {
    const label = await addLabel({ name, color: nextLabelColor(props.labels) })
    state.label_ids.push(label.id)
  })
}

async function submit() {
  const { list_id, place, ...fields } = state
  const before = placeOf(props.card)
  const sameLevel = cardLevel(fields.type) === cardLevel(props.card.type)
  const parent = sameLevel || cardLevel(fields.type) === 1 ? fields.parent_id : undefined
  const keepsParent = parent === props.card.parent_id ? sameLevel : epicItems.value.some(item => item.value === parent)
  const saved = await attempt(async () => {
    try {
      await editCard(props.card, {
        ...fields,
        version,
        start_date: fields.start_date || null,
        due_date: fields.due_date || null,
        assigned_to_id: fields.assigned_to_id ?? null,
        parent_id: (keepsParent && parent) || null
      })
    } catch (err) {
      if ((err as { data?: ApiErrorBody }).data?.error?.code !== 'card_changed') throw err
      outdated.value = true
    }
  })
  if (!saved || outdated.value) return
  const { card, list, lists } = props
  const target = lists.find(item => item.id === list_id && item.id !== list.id)
  open.value = false
  if (target && !await attempt(() => moveCard(card, list, target))) return
  if (place !== before) {
    await attempt(() => planCard(card, { sprint_id: ['board', 'backlog'].includes(place) ? null : place, in_backlog: place === 'backlog' }))
  }
}

async function loadLatest() {
  if (await attempt(() => load(props.card))) fill()
}

async function remove() {
  open.value = false // first, or the live update reports the open card as missing
  await removeCard(props.card)
}

async function archive() {
  const { card } = props
  if (await attempt(() => archiveCard(card))) open.value = false
}

// Closing by a stray click must not lose what was typed.
const discarding = ref(false)
function close() {
  if (locked.value || JSON.stringify(state) === filled) open.value = false
  else discarding.value = true
}

async function discard() {
  fill()
  open.value = false
}

function validate() {
  return state.start_date && state.due_date && state.due_date.slice(0, 10) < state.start_date
    ? [{ name: 'due_date', message: t('card.dueBeforeStart') }]
    : []
}

const tabs = computed(() => [
  { label: t('comments.title'), slot: 'comments' as const, badge: detail.value?.comments.length || undefined },
  { label: t('history.title'), slot: 'history' as const }
])
</script>

<template>
  <UModal
    :open="open"
    :title="`${boardKey}-${card.number}`"
    :description="locked ? t('card.one') : t('card.edit')"
    :ui="{
      content: ['max-sm:h-dvh max-sm:max-h-dvh max-sm:w-screen max-sm:rounded-none', isPublic ? 'max-w-xl' : 'max-w-5xl'],
      description: 'sr-only',
      footer: 'flex-wrap justify-end'
    }"
    @update:open="close"
  >
    <template #title>
      <span class="flex items-center gap-2 text-sm font-medium text-muted">
        <UIcon
          :name="cardTypes[state.type].icon"
          class="size-4"
          :class="cardTypes[state.type].color"
        />
        {{ boardKey }}-{{ card.number }}
      </span>
    </template>
    <template
      v-if="!isPublic"
      #actions
    >
      <UButton
        v-if="detail?.id === card.id"
        :label="detail.is_watching ? t('card.watching') : t('card.watch')"
        :icon="detail.is_watching ? 'i-lucide-bell-ring' : 'i-lucide-bell'"
        :aria-pressed="detail.is_watching"
        color="neutral"
        :variant="detail.is_watching ? 'soft' : 'ghost'"
        size="sm"
        @click="attempt(() => watchCard(card, !detail!.is_watching))"
      />
      <UButton
        icon="i-lucide-link"
        color="neutral"
        variant="ghost"
        size="sm"
        :aria-label="t('card.copyLink')"
        @click="copyLink"
      />
    </template>
    <template #body>
      <UAlert
        v-if="card.is_archived"
        color="neutral"
        variant="subtle"
        icon="i-lucide-archive"
        :title="t('card.isArchived')"
        :actions="canEdit ? [{ label: t('common.restore'), color: 'neutral', loadingAuto: true, onClick: () => { attempt(() => restoreCard(card)) } }] : []"
        class="mb-4"
      />
      <UAlert
        v-if="outdated"
        color="warning"
        variant="subtle"
        icon="i-lucide-triangle-alert"
        :title="t('card.outdated')"
        :description="t('card.outdatedText')"
        :actions="[{ label: t('card.loadLatest'), color: 'warning', onClick: loadLatest }]"
        class="mb-4"
      />
      <p
        v-if="detail?.id === card.id && detail.parent && card.type === 'subtask'"
        class="mb-4 text-sm"
      >
        {{ t('card.subtaskOf') }}
        <ULink
          :to="{ query: { ...route.query, card: detail.parent.number } }"
          class="font-medium text-primary"
        >{{ boardKey }}-{{ detail.parent.number }} {{ detail.parent.title }}</ULink>
      </p>
      <!-- The form takes no box itself: its details stand beside what is below it, which has forms of its own. -->
      <div
        class="grid gap-6"
        :class="{ 'md:grid-cols-[minmax(0,1fr)_20rem] md:grid-rows-[auto_1fr]': !isPublic }"
      >
        <UForm
          :id="formId"
          :state="state"
          :validate="validate"
          :disabled="locked"
          class="contents"
          @submit="submit"
        >
          <div class="flex min-w-0 flex-col gap-4">
            <UFormField
              :label="t('common.title')"
              name="title"
              :ui="{ label: 'sr-only', container: 'mt-0' }"
            >
              <!-- Grows with a long title, which is still a single line. -->
              <UTextarea
                :model-value="state.title"
                variant="ghost"
                autoresize
                :rows="1"
                maxlength="255"
                required
                class="-mx-2.5 w-[calc(100%+1.25rem)]"
                :ui="{ base: 'resize-none text-xl font-semibold tracking-tight text-highlighted md:text-2xl' }"
                @update:model-value="value => state.title = String(value).replace(/\s*\n\s*/g, ' ')"
                @keydown.enter.prevent="($event.target as HTMLTextAreaElement).form?.requestSubmit()"
              />
            </UFormField>
            <UFormField
              :label="t('common.description')"
              name="description"
            >
              <LazyMarkdownEditor
                v-model="state.description"
                :label="t('common.description')"
                :disabled="locked"
              />
            </UFormField>
          </div>
          <div
            class="flex min-w-0 flex-col gap-3 self-start rounded-xl bg-muted p-4"
            :class="{ 'md:row-span-2': !isPublic }"
          >
            <UFormField name="is_completed">
              <USwitch
                v-model="state.is_completed"
                :label="t('card.completed')"
              />
            </UFormField>
            <UFormField
              v-if="!isPublic"
              :label="t('card.column')"
              name="list_id"
            >
              <USelect
                v-model="state.list_id"
                :items="columns"
                class="w-full"
              />
            </UFormField>
            <UFormField
              v-if="!isPublic"
              :label="t('card.assignedTo')"
              name="assigned_to_id"
            >
              <USelectMenu
                v-model="state.assigned_to_id"
                :items="assignees"
                :avatar="assignees.find(item => item.value === state.assigned_to_id)?.avatar"
                value-key="value"
                :placeholder="t('common.nobody')"
                :clear="!locked"
                class="w-full"
              />
            </UFormField>
            <div class="grid grid-cols-2 gap-3">
              <UFormField
                :label="t('card.priority')"
                name="priority"
              >
                <USelect
                  v-model="state.priority"
                  :items="toItems(cardPriorities)"
                  :icon="cardPriorities[state.priority].icon"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('card.type')"
                name="type"
              >
                <USelect
                  v-model="state.type"
                  :items="isPublic ? toItems(cardTypes) : typeItems"
                  :icon="cardTypes[state.type].icon"
                  class="w-full"
                />
              </UFormField>
            </div>
            <UFormField
              :label="t('card.labels')"
              name="label_ids"
            >
              <USelectMenu
                v-model="state.label_ids"
                :items="labelItems"
                value-key="value"
                multiple
                :create-item="!locked"
                :placeholder="t('common.none')"
                class="w-full"
                @create="createLabel"
              >
                <template
                  v-if="state.label_ids.length"
                  #default
                >
                  <span class="flex flex-wrap gap-1">
                    <TaskLabel
                      v-for="label in labels.filter(label => state.label_ids.includes(label.id))"
                      :key="label.id"
                      :label="label"
                    />
                  </span>
                </template>
                <template #item-leading="{ item }">
                  <span
                    class="size-4 rounded-full"
                    :style="{ backgroundColor: item.color }"
                  />
                </template>
              </USelectMenu>
            </UFormField>
            <UFormField
              v-if="!isPublic && cardLevel(state.type) === 1 && epicItems.length"
              :label="t('card.epic')"
              name="parent_id"
            >
              <USelectMenu
                v-model="state.parent_id"
                :items="epicItems"
                value-key="value"
                :placeholder="t('common.none')"
                :clear="!locked"
                class="w-full"
              />
            </UFormField>
            <div
              v-if="!isPublic"
              class="grid grid-cols-2 gap-3"
            >
              <UFormField
                :label="t('card.sprint')"
                name="place"
              >
                <USelect
                  v-model="state.place"
                  :items="placeItems"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('card.estimate')"
                name="estimate"
              >
                <UInputNumber
                  v-model="state.estimate"
                  :min="0"
                  :max="999"
                  :placeholder="t('card.points')"
                  class="w-full"
                />
              </UFormField>
            </div>
            <UFormField
              v-if="!isPublic"
              :label="t('card.startDate')"
              name="start_date"
            >
              <DateField
                v-model="state.start_date"
                :label="t('card.startDate')"
                :disabled="locked"
              />
            </UFormField>
            <UFormField
              :label="t('card.dueDate')"
              name="due_date"
            >
              <DateField
                v-model="state.due_date"
                :label="t('card.dueDate')"
                time
                :disabled="locked"
              />
            </UFormField>
          </div>
        </UForm>

        <div
          v-if="!isPublic"
          class="flex min-w-0 flex-col gap-6 md:col-start-1"
        >
          <template v-if="detail?.id === card.id">
            <TaskChildren
              v-if="card.type !== 'subtask'"
              :card="card"
              :board-key="boardKey"
            />
            <TaskChecklist :card="card" />
            <TaskLinks
              :card="card"
              :board-key="boardKey"
            />
            <TaskDevelopment />
            <TaskAttachments :card="card" />
            <TaskTime
              :card="card"
              :board-key="boardKey"
            />
            <UTabs
              :items="tabs"
              variant="link"
            >
              <template #comments>
                <TaskComments
                  :card="card"
                  class="pt-2"
                />
              </template>
              <template #history>
                <TaskHistory class="pt-2" />
              </template>
            </UTabs>
          </template>
          <USkeleton
            v-else
            class="h-32"
          />
        </div>
      </div>
    </template>
    <template
      v-if="!locked"
      #footer
    >
      <DeleteModal
        v-model:open="discarding"
        :title="t('card.discard')"
        :name="`${boardKey}-${card.number}`"
        question="confirm.discard"
        :confirm="t('card.discardShort')"
        :action="discard"
      />
      <DeleteModal
        v-if="canManage"
        :title="t('card.delete')"
        :name="card.title"
        :action="remove"
      >
        <UButton
          :label="t('common.delete')"
          color="error"
          variant="ghost"
        />
      </DeleteModal>
      <UButton
        :label="t('card.archive')"
        icon="i-lucide-archive"
        color="neutral"
        variant="ghost"
        class="mr-auto"
        loading-auto
        @click="archive"
      />
      <UButton
        :label="t('common.cancel')"
        color="neutral"
        variant="outline"
        @click="close"
      />
      <UButton
        type="submit"
        :form="formId"
        :label="t('common.save')"
      />
    </template>
  </UModal>
</template>
