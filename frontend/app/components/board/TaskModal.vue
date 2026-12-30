<script setup lang="ts">
import type { ApiErrorBody, BoardList, Card, Label } from '~/types/api'

const props = defineProps<{ card: Card, list: BoardList, lists: BoardList[], labels: Label[], boardKey: string, readonly?: boolean }>()
const open = defineModel<boolean>('open', { default: false })
const { people, canManage, editCard, moveCard, removeCard, archiveCard, restoreCard, canEdit, addLabel } = useBoard()
const { detail, load, watchCard } = useCard()
const attempt = useErrorToast()
const toast = useToast()
const route = useRoute()
const formId = useId()
// Public boards show the card alone; people who may only view a board see all of it.
const isPublic = computed(() => props.card.version === undefined)

const locked = computed(() => props.readonly || props.card.is_archived)

function savedState() {
  const { card } = props
  return {
    title: card.title,
    description: card.description,
    type: card.type,
    priority: card.priority,
    label_ids: [...card.label_ids],
    is_completed: card.is_completed,
    due_date: card.due_date?.slice(0, 16) ?? '', // what datetime-local accepts
    assigned_to_id: card.assigned_to_id ?? undefined,
    list_id: props.list.id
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
    toast.add({ title: 'Link copied', color: 'success' })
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
    ? [...items, { value: current, label: 'Former member' }]
    : items
})

async function createLabel(name: string) {
  await attempt(async () => {
    const label = await addLabel({ name, color: nextLabelColor(props.labels) })
    state.label_ids.push(label.id)
  })
}

async function submit() {
  const { list_id, ...fields } = state
  const saved = await attempt(async () => {
    try {
      await editCard(props.card, {
        ...fields,
        version,
        due_date: fields.due_date || null,
        assigned_to_id: fields.assigned_to_id ?? null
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
  if (target) await attempt(() => moveCard(card, list, target))
}

async function loadLatest() {
  if (await attempt(() => load(props.card))) fill()
}

async function archive() {
  const { card } = props
  if (await attempt(() => archiveCard(card))) open.value = false
}

const tabs = computed(() => [
  { label: 'Comments', slot: 'comments' as const, badge: detail.value?.comments.length || undefined },
  { label: 'History', slot: 'history' as const }
])
</script>

<template>
  <UModal
    v-model:open="open"
    :title="`${boardKey}-${card.number}`"
    :description="locked ? 'Task' : 'Edit task'"
    :ui="{ content: isPublic ? 'max-w-xl' : 'max-w-4xl', footer: 'justify-end' }"
  >
    <template
      v-if="!isPublic"
      #actions
    >
      <UButton
        v-if="detail?.id === card.id"
        :label="detail.is_watching ? 'Watching' : 'Watch'"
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
        aria-label="Copy link to this card"
        @click="copyLink"
      />
    </template>
    <template #body>
      <UAlert
        v-if="card.is_archived"
        color="neutral"
        variant="subtle"
        icon="i-lucide-archive"
        title="This card is archived"
        :actions="canEdit ? [{ label: 'Restore', color: 'neutral', loadingAuto: true, onClick: () => { attempt(() => restoreCard(card)) } }] : []"
        class="mb-4"
      />
      <UAlert
        v-if="outdated"
        color="warning"
        variant="subtle"
        icon="i-lucide-triangle-alert"
        title="Somebody else changed this card"
        description="Your changes are not saved. Copy what you need, then load the latest version."
        :actions="[{ label: 'Load latest version', color: 'warning', onClick: loadLatest }]"
        class="mb-4"
      />
      <UForm
        :id="formId"
        :state="state"
        :disabled="locked"
        class="grid gap-6"
        :class="{ 'md:grid-cols-[1fr_16rem]': !isPublic }"
        @submit="submit"
      >
        <div class="flex min-w-0 flex-col gap-4">
          <UFormField
            label="Title"
            name="title"
            required
          >
            <UInput
              v-model="state.title"
              maxlength="255"
              required
              class="w-full"
            />
          </UFormField>
          <UFormField
            label="Description"
            name="description"
          >
            <UTextarea
              v-model="state.description"
              autoresize
              :rows="5"
              :maxrows="20"
              class="w-full"
            />
          </UFormField>
          <UFormField name="is_completed">
            <USwitch
              v-model="state.is_completed"
              label="Completed"
            />
          </UFormField>
        </div>
        <div class="flex min-w-0 flex-col gap-4">
          <div class="grid grid-cols-2 gap-4 md:grid-cols-1">
            <UFormField
              label="Type"
              name="type"
            >
              <USelect
                v-model="state.type"
                :items="toItems(cardTypes)"
                :icon="cardTypes[state.type].icon"
                class="w-full"
              />
            </UFormField>
            <UFormField
              label="Priority"
              name="priority"
            >
              <USelect
                v-model="state.priority"
                :items="toItems(cardPriorities)"
                :icon="cardPriorities[state.priority].icon"
                class="w-full"
              />
            </UFormField>
          </div>
          <UFormField
            label="Labels"
            name="label_ids"
          >
            <USelectMenu
              v-model="state.label_ids"
              :items="labelItems"
              value-key="value"
              multiple
              :create-item="!locked"
              placeholder="None"
              class="w-full"
              @create="createLabel"
            >
              <template #item-leading="{ item }">
                <span
                  class="size-4 rounded-full"
                  :style="{ backgroundColor: item.color }"
                />
              </template>
            </USelectMenu>
          </UFormField>
          <UFormField
            label="Due date"
            name="due_date"
          >
            <div class="flex gap-2">
              <UInput
                v-model="state.due_date"
                type="datetime-local"
                class="min-w-0 flex-1"
              />
              <UButton
                v-if="state.due_date && !locked"
                icon="i-lucide-x"
                aria-label="Clear due date"
                color="neutral"
                variant="ghost"
                @click="state.due_date = ''"
              />
            </div>
          </UFormField>
          <template v-if="!isPublic">
            <UFormField
              label="Assigned to"
              name="assigned_to_id"
            >
              <USelectMenu
                v-model="state.assigned_to_id"
                :items="assignees"
                value-key="value"
                placeholder="Nobody"
                :clear="!locked"
                class="w-full"
              />
            </UFormField>
            <UFormField
              label="Column"
              name="list_id"
            >
              <USelect
                v-model="state.list_id"
                :items="columns"
                class="w-full"
              />
            </UFormField>
          </template>
        </div>
      </UForm>

      <div
        v-if="!isPublic"
        class="mt-6 flex flex-col gap-6 border-t border-default pt-6"
      >
        <template v-if="detail?.id === card.id">
          <TaskChecklist :card="card" />
          <TaskAttachments :card="card" />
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
    </template>
    <template
      v-if="!locked"
      #footer
    >
      <DeleteModal
        v-if="canManage"
        kind="task"
        :name="card.title"
        :action="() => removeCard(list, card)"
      >
        <UButton
          label="Delete"
          color="error"
          variant="ghost"
        />
      </DeleteModal>
      <UButton
        label="Archive"
        icon="i-lucide-archive"
        color="neutral"
        variant="ghost"
        class="mr-auto"
        loading-auto
        @click="archive"
      />
      <UButton
        label="Cancel"
        color="neutral"
        variant="outline"
        @click="open = false"
      />
      <UButton
        type="submit"
        :form="formId"
        label="Save"
      />
    </template>
  </UModal>
</template>
