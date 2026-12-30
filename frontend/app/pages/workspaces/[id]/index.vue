<script setup lang="ts">
import type { Invitation, Person, WorkspaceDetail, WorkspaceRole } from '~/types/api'

definePageMeta({ middleware: 'auth' })

const route = useRoute()
const id = route.params.id as string
const api = useApi()
const { user } = useAuth()
const { load: loadBoards } = useBoards()
const { rename, setTimeRules, remove } = useWorkspaces()
const attempt = useErrorToast()
const toast = useToast()

const workspace = ref<WorkspaceDetail | null>(null)
const error = ref('')
const isAdmin = computed(() => workspace.value?.role === 'admin')
useSeoMeta({ title: () => workspace.value?.name ?? t('common.workspace') })

const roles: { label: string, value: WorkspaceRole, description: string }[] = [
  { label: t('workspace.admin'), value: 'admin', description: t('workspace.adminText') },
  { label: t('workspace.member'), value: 'member', description: t('workspace.memberText') },
  { label: t('workspace.viewer'), value: 'viewer', description: t('workspace.viewerText') }
]
const invited = reactive({ email: '', role: 'member' as WorkspaceRole })
const name = ref('')
const workday = ref(8)
const membersSeeTime = ref(false)

async function load() {
  workspace.value = await api<WorkspaceDetail>(`/workspaces/${id}`)
  name.value = workspace.value.name
  workday.value = workspace.value.workday_minutes / 60
  membersSeeTime.value = workspace.value.members_see_time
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
  toast.add({ title: t('workspace.renamed'), color: 'success' })
}

async function saveTimeRules() {
  const rules = { workday_minutes: Math.round(workday.value * 60), members_see_time: membersSeeTime.value }
  if (!await attempt(() => setTimeRules(id, rules))) return
  toast.add({ title: t('time.rulesSaved'), color: 'success' })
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
  toast.add({ title: t('workspace.sent', { email }), color: 'success' })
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
  <div class="mx-auto max-w-4xl">
    <UEmpty
      v-if="error"
      variant="naked"
      icon="i-lucide-users"
      :title="error"
      :description="t('workspace.gone')"
      :actions="[{ label: t('common.goHome'), to: '/' }]"
    />
    <USkeleton
      v-else-if="!workspace"
      class="h-64"
    />
    <div
      v-else
      class="flex flex-col gap-8"
    >
      <UPageHeader
        :title="workspace.name"
        class="mb-0"
      />

      <section class="flex flex-col gap-4">
        <h2 class="text-lg font-bold">
          {{ t('workspace.members') }}
        </h2>
        <PersonPicker
          v-if="isAdmin"
          :placeholder="t('workspace.addSomebody')"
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
              :aria-label="t('people.roleOf', { name: personName(person) })"
              class="w-36"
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
              :title="person.id === user?.id ? t('workspace.leave') : t('workspace.remove')"
              :question="person.id === user?.id ? 'confirm.leave' : 'confirm.remove'"
              :confirm="person.id === user?.id ? t('workspace.leaveShort') : t('workspace.removeShort')"
              :name="person.id === user?.id ? workspace.name : personName(person)"
              :action="() => removePerson(person)"
            >
              <UButton
                :icon="person.id === user?.id ? 'i-lucide-log-out' : 'i-lucide-user-minus'"
                color="error"
                variant="ghost"
                :aria-label="person.id === user?.id ? t('workspace.leave') : t('common.removeOf', { name: personName(person) })"
              />
            </DeleteModal>
          </PersonRow>
        </ul>
      </section>

      <template v-if="isAdmin">
        <section class="flex flex-col gap-4">
          <h2 class="text-lg font-bold">
            {{ t('workspace.inviteTitle') }}
          </h2>
          <form
            class="flex flex-col gap-2 sm:flex-row"
            @submit.prevent="invite"
          >
            <UInput
              v-model="invited.email"
              type="email"
              placeholder="name@example.com"
              :aria-label="t('workspace.inviteEmail')"
              required
              class="flex-1"
            />
            <USelect
              v-model="invited.role"
              :items="roles"
              :aria-label="t('workspace.inviteRole')"
              class="sm:w-36"
              :ui="{ content: 'min-w-fit' }"
            />
            <UButton
              type="submit"
              :label="t('workspace.invite')"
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
                {{ t('workspace.until', { role: roles.find(role => role.value === invitation.role)!.label, date: formatMoment(invitation.expires_at) }) }}
              </span>
              <UButton
                :label="t('workspace.revoke')"
                color="error"
                variant="ghost"
                size="sm"
                :aria-label="t('workspace.revokeOf', { email: invitation.email })"
                @click="attempt(() => revoke(invitation))"
              />
            </li>
          </ul>
        </section>

        <section class="flex flex-col gap-4">
          <h2 class="text-lg font-bold">
            {{ t('common.settings') }}
          </h2>
          <form
            class="flex gap-2"
            @submit.prevent="saveName"
          >
            <UInput
              v-model="name"
              :aria-label="t('workspace.name')"
              maxlength="255"
              required
              class="flex-1"
            />
            <UButton
              type="submit"
              :label="t('common.rename')"
              variant="outline"
              :disabled="!name.trim() || name.trim() === workspace.name"
            />
          </form>
          <form
            class="flex flex-col items-start gap-4"
            @submit.prevent="saveTimeRules"
          >
            <UFormField
              :label="t('time.workday')"
              :description="t('time.workdayText')"
            >
              <UInputNumber
                v-model="workday"
                :min="0.5"
                :max="24"
                :step="0.5"
                required
                class="w-36"
              />
            </UFormField>
            <USwitch
              v-model="membersSeeTime"
              :label="t('time.membersSee')"
              :description="t('time.membersSeeText')"
            />
            <UButton
              type="submit"
              :label="t('time.saveRules')"
              variant="outline"
            />
          </form>
          <DeleteModal
            :title="t('workspace.delete')"
            :name="workspace.name"
            :action="removeWorkspace"
          >
            <UButton
              :label="t('workspace.delete')"
              icon="i-lucide-trash-2"
              color="error"
              variant="outline"
              class="self-start"
            />
          </DeleteModal>
        </section>
      </template>
    </div>
  </div>
</template>
