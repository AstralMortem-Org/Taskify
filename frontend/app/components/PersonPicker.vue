<script setup lang="ts">
import type { Person } from '~/types/api'

// Finds a user and hands them to `add`; `exclude` are already there.
const props = defineProps<{ placeholder: string, exclude: string[], add: (person: Person) => Promise<unknown> }>()
const api = useApi()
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
  .filter(person => !props.exclude.includes(person.id))
  .map(person => ({
    person,
    label: personName(person),
    // Anybody can register an address that is not theirs.
    description: person.email_verified ? person.email : `${person.email} (not confirmed)`,
    avatar: { src: avatarSrc(person), alt: personName(person) }
  })))

// Only a trigger to add somebody: emptied again so that the picker shows its placeholder.
const picked = ref<typeof candidates.value[number]>()
watch(picked, async (item) => {
  if (!item) return
  if (await attempt(() => props.add(item.person))) term.value = ''
  picked.value = undefined
})
</script>

<template>
  <USelectMenu
    v-model:search-term="term"
    v-model="picked"
    :items="candidates"
    :loading="searching"
    ignore-filter
    icon="i-lucide-user-plus"
    :placeholder="placeholder"
    :search-input="{ placeholder: 'Search by email or username' }"
    class="w-full"
  >
    <template #empty>
      {{ term.trim().length < 2 ? 'Type at least 2 characters' : searching ? 'Searching…' : 'Nobody found' }}
    </template>
  </USelectMenu>
</template>
