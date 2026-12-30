<script setup lang="ts">
import type { Person } from '~/types/api'

const { board, isOwner, addMember, removeMember, setVisibility } = useBoard()
const api = useApi()
const toast = useToast()
const attempt = useErrorToast()

const term = ref('')
const found = ref<Person[]>([])
const searching = ref(false)

watch(term, (text, _, onCleanup) => {
  let stale = false
  found.value = []
  searching.value = text.trim().length >= 2
  if (!searching.value) return
  const timer = setTimeout(async () => {
    const people = await api<Person[]>('/users', { query: { search: text.trim() } }).catch(() => [])
    if (stale) return
    found.value = people
    searching.value = false
  }, 300)
  onCleanup(() => {
    stale = true
    clearTimeout(timer)
  })
})

const candidates = computed(() => found.value
  .filter(person => !board.value?.members.some(member => member.id === person.id))
  .map(person => ({
    person,
    label: personName(person),
    description: person.email,
    avatar: { src: avatarSrc(person), alt: personName(person) }
  })))

// Only a trigger to add somebody: emptied again so that the picker shows its placeholder.
const picked = ref<typeof candidates.value[number]>()
watch(picked, async (item) => {
  if (!item) return
  if (await attempt(() => addMember(item.person))) term.value = ''
  picked.value = undefined
})

const publicLink = computed(() => `${location.origin}/public/${board.value?.public_hash}`)

function copyLink() {
  return attempt(async () => {
    await navigator.clipboard.writeText(publicLink.value)
    toast.add({ title: 'Public link copied', color: 'success' })
  })
}
</script>

<template>
  <UModal
    v-if="board"
    title="Board members"
  >
    <button
      type="button"
      aria-label="Members and sharing"
      class="cursor-pointer rounded-full outline-primary focus-visible:outline-2"
    >
      <UAvatarGroup
        :max="3"
        size="sm"
      >
        <UserAvatar
          v-for="person in [board.owner, ...board.members]"
          :key="person.id"
          :person="person"
        />
      </UAvatarGroup>
    </button>

    <template #body>
      <div class="flex flex-col gap-6">
        <USelectMenu
          v-if="isOwner"
          v-model:search-term="term"
          v-model="picked"
          :items="candidates"
          :loading="searching"
          ignore-filter
          icon="i-lucide-user-plus"
          placeholder="Add a member"
          :search-input="{ placeholder: 'Search by email or username' }"
          class="w-full"
        >
          <template #empty>
            {{ term.trim().length < 2 ? 'Type at least 2 characters' : searching ? 'Searching…' : 'Nobody found' }}
          </template>
        </USelectMenu>

        <ul class="flex flex-col gap-3">
          <li
            v-for="person in [board.owner, ...board.members]"
            :key="person.id"
            class="flex items-center gap-3"
          >
            <UserAvatar
              :person="person"
              size="xl"
            />
            <div class="min-w-0 flex-1">
              <p class="truncate font-semibold">
                {{ personName(person) }}
              </p>
              <p class="truncate text-sm text-muted">
                {{ person.email }}
              </p>
            </div>
            <UBadge
              v-if="person.id === board.owner_id"
              label="Owner"
              variant="subtle"
            />
            <UButton
              v-else-if="isOwner"
              icon="i-lucide-user-minus"
              color="error"
              variant="ghost"
              loading-auto
              :aria-label="`Remove ${personName(person)}`"
              @click="() => attempt(() => removeMember(person))"
            />
          </li>
        </ul>

        <div
          v-if="isOwner || board.is_public"
          class="flex flex-col gap-3 border-t border-default pt-4"
        >
          <USwitch
            v-if="isOwner"
            :model-value="board.is_public"
            label="Public link"
            description="Anybody with the link can view this board."
            @update:model-value="value => attempt(() => setVisibility(value))"
          />
          <div
            v-if="board.is_public"
            class="flex gap-2"
          >
            <UInput
              :model-value="publicLink"
              readonly
              aria-label="Public link"
              class="flex-1"
            />
            <UButton
              icon="i-lucide-copy"
              variant="soft"
              aria-label="Copy public link"
              @click="copyLink"
            />
          </div>
        </div>
      </div>
    </template>
  </UModal>
</template>
