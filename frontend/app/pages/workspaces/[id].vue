<script setup lang="ts">
import type { Invitation, Person, WorkspaceDetail, WorkspaceRole } from '~/types/api'

definePageMeta({ middleware: 'auth' })

const route = useRoute()
const id = route.params.id as string
const api = useApi()
const { user } = useAuth()
const { load: loadBoards } = useBoards()
const { rename, remove } = useWorkspaces()
const attempt = useErrorToast()
const toast = useToast()

const workspace = ref<WorkspaceDetail | null>(null)
const error = ref('')
const isAdmin = computed(() => workspace.value?.role === 'admin')
useSeoMeta({ title: () => workspace.value?.name ?? 'Workspace' })

const roles: { label: string, value: WorkspaceRole, description: string }[] = [
  { label: 'Admin', value: 'admin', description: 'Manages people and every board' },
  { label: 'Member', value: 'member', description: 'Creates boards and edits open ones' },
  { label: 'Viewer', value: 'viewer', description: 'Reads open boards' }
]
const invited = reactive({ email: '', role: 'member' as WorkspaceRole })
const name = ref('')

async function load() {
  workspace.value = await api<WorkspaceDetail>(`/workspaces/${id}`)
  name.value = workspace.value.name
}

onMounted(async () => {
  try {
    await load()
  } catch (err) {
    error.value = apiErrorMessage(err)
  }
  // Somebody who has just accepted an invitation does not have its boards listed yet.
  await attempt(loadBoards)
})

async function saveName() {
  if (!await attempt(() => rename(id, name.value))) return
  workspace.value!.name = name.value.trim()
  toast.add({ title: 'Workspace renamed', color: 'success' })
}

async function setRole(person: Person, role: WorkspaceRole) {
  await api(`/workspaces/${id}/members/${person.id}`, { method: 'PUT', body: { role } })
  await load()
}

async function removePerson(person: Person) {
  await api(`/workspaces/${id}/members/${person.id}`, { method: 'DELETE' })
  if (person.id !== user.value?.id) return load()
  await loadBoards()
  await navigateTo('/')
}

async function invite() {
  const { email } = invited
  if (!await attempt(() => api(`/workspaces/${id}/invitations`, { method: 'POST', body: invited }))) return
  invited.email = ''
  toast.add({ title: `Invitation sent to ${email}`, color: 'success' })
  await attempt(load)
}

async function revoke(invitation: Invitation) {
  await api(`/invitations/${invitation.id}`, { method: 'DELETE' })
  await load()
}

async function removeWorkspace() {
  await remove(id)
  await navigateTo('/')
}
</script>

<template>
  <UCard class="rounded-4xl">
    <UEmpty
      v-if="error"
      variant="naked"
      icon="i-lucide-users"
      :title="error"
      description="It may have been deleted, or you are no longer in it."
      :actions="[{ label: 'Go home', to: '/' }]"
    />
    <USkeleton
      v-else-if="!workspace"
      class="h-64"
    />
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <h1 class="border-b border-default pb-4 text-2xl font-bold wrap-anywhere">
        {{ workspace.name }}
      </h1>

      <section class="flex flex-col gap-4">
        <h2 class="text-lg font-bold">
          Members
        </h2>
        <PersonPicker
          v-if="isAdmin"
          placeholder="Add somebody who has an account"
          :exclude="workspace.members.map(person => person.id)"
          :add="person => setRole(person, 'member')"
        />
        <ul class="flex flex-col gap-3">
          <PersonRow
            v-for="person in workspace.members"
            :key="person.id"
            :person="person"
          >
            <USelect
              v-if="isAdmin"
              :model-value="person.role"
              :items="roles"
              :aria-label="`Role of ${personName(person)}`"
              class="w-28"
              :ui="{ content: 'min-w-fit' }"
              @update:model-value="role => attempt(() => setRole(person, role))"
            />
            <UBadge
              v-else
              :label="roles.find(role => role.value === person.role)?.label"
              variant="subtle"
              color="neutral"
            />
            <DeleteModal
              v-if="isAdmin || person.id === user?.id"
              :verb="person.id === user?.id ? 'Leave' : 'Remove'"
              :kind="person.id === user?.id ? 'workspace' : 'member'"
              :name="person.id === user?.id ? workspace.name : personName(person)"
              :action="() => removePerson(person)"
            >
              <UButton
                :icon="person.id === user?.id ? 'i-lucide-log-out' : 'i-lucide-user-minus'"
                color="error"
                variant="ghost"
                :aria-label="person.id === user?.id ? 'Leave workspace' : `Remove ${personName(person)}`"
              />
            </DeleteModal>
          </PersonRow>
        </ul>
      </section>

      <template v-if="isAdmin">
        <section class="flex flex-col gap-4">
          <h2 class="text-lg font-bold">
            Invite by email
          </h2>
          <form
            class="flex flex-col gap-2 sm:flex-row"
            @submit.prevent="invite"
          >
            <UInput
              v-model="invited.email"
              type="email"
              placeholder="name@example.com"
              aria-label="Email to invite"
              required
              class="flex-1"
            />
            <USelect
              v-model="invited.role"
              :items="roles"
              aria-label="Role of the invited person"
              class="sm:w-32"
              :ui="{ content: 'min-w-fit' }"
            />
            <UButton
              type="submit"
              label="Invite"
              class="justify-center"
            />
          </form>
          <ul
            v-if="workspace.invitations.length"
            class="flex flex-col gap-2"
          >
            <li
              v-for="invitation in workspace.invitations"
              :key="invitation.id"
              class="flex items-center gap-3"
            >
              <span class="min-w-0 flex-1 truncate">{{ invitation.email }}</span>
              <span class="shrink-0 text-sm text-muted">
                {{ roles.find(role => role.value === invitation.role)?.label }}, until {{ formatMoment(invitation.expires_at) }}
              </span>
              <UButton
                label="Revoke"
                color="error"
                variant="ghost"
                size="sm"
                :aria-label="`Revoke the invitation of ${invitation.email}`"
                @click="attempt(() => revoke(invitation))"
              />
            </li>
          </ul>
        </section>

        <section class="flex flex-col gap-4">
          <h2 class="text-lg font-bold">
            Settings
          </h2>
          <form
            class="flex gap-2"
            @submit.prevent="saveName"
          >
            <UInput
              v-model="name"
              aria-label="Workspace name"
              maxlength="255"
              required
              class="flex-1"
            />
            <UButton
              type="submit"
              label="Rename"
              variant="outline"
              :disabled="!name.trim() || name.trim() === workspace.name"
            />
          </form>
          <DeleteModal
            kind="workspace"
            :name="workspace.name"
            :action="removeWorkspace"
          >
            <UButton
              label="Delete workspace"
              icon="i-lucide-trash-2"
              color="error"
              variant="outline"
              class="self-start"
            />
          </DeleteModal>
        </section>
      </template>
    </div>
  </UCard>
</template>
