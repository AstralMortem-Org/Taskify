<script setup lang="ts">
import type { BoardPerson, BoardRole } from '~/types/api'

const { board, canManage, setMember, removeMember, setVisibility } = useBoard()
const { workspaces } = useWorkspaces()
const toast = useToast()
const attempt = useErrorToast()

const roles: { label: string, value: BoardRole }[] = [
  { label: 'Editor', value: 'editor' },
  { label: 'Viewer', value: 'viewer' }
]
const workspaceName = computed(() => workspaces.value?.find(workspace => workspace.id === board.value?.workspace_id)?.name)
const added = computed(() => board.value?.people.filter(person => person.role || person.id === board.value?.owner_id).map(person => person.id) ?? [])

function standing(person: BoardPerson) {
  if (person.id === board.value?.owner_id) return 'Owner'
  if (person.role) return person.role === 'editor' ? 'Editor' : 'Viewer'
  return person.right === 'manage' ? 'Workspace admin' : person.right === 'edit' ? 'Workspace member' : 'Workspace viewer'
}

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
          v-for="person in board.people"
          :key="person.id"
          :person="person"
        />
      </UAvatarGroup>
    </button>

    <template #body>
      <div class="flex flex-col gap-6">
        <PersonPicker
          v-if="canManage"
          placeholder="Add a member"
          :exclude="added"
          :add="person => setMember(person, 'editor')"
        />

        <ul class="flex flex-col gap-3">
          <PersonRow
            v-for="person in board.people"
            :key="person.id"
            :person="person"
          >
            <template v-if="canManage && person.role && person.id !== board.owner_id">
              <USelect
                :model-value="person.role"
                :items="roles"
                :aria-label="`Role of ${personName(person)}`"
                class="w-28"
                @update:model-value="role => attempt(() => setMember(person, role))"
              />
              <UButton
                icon="i-lucide-user-minus"
                color="error"
                variant="ghost"
                loading-auto
                :aria-label="`Remove ${personName(person)}`"
                @click="() => attempt(() => removeMember(person))"
              />
            </template>
            <UBadge
              v-else
              :label="standing(person)"
              variant="subtle"
              :color="person.id === board.owner_id ? 'primary' : 'neutral'"
            />
          </PersonRow>
        </ul>

        <div
          v-if="canManage || board.is_public"
          class="flex flex-col gap-4 border-t border-default pt-4"
        >
          <template v-if="canManage">
            <USwitch
              :model-value="board.is_shared"
              :label="`Open to ${workspaceName ?? 'the workspace'}`"
              description="Its members can edit this board and its viewers can read it. Admins always can."
              @update:model-value="value => attempt(() => setVisibility({ is_shared: value }))"
            />
            <USwitch
              :model-value="board.is_public"
              label="Public link"
              description="Anybody with the link can view this board."
              @update:model-value="value => attempt(() => setVisibility({ is_public: value }))"
            />
          </template>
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
